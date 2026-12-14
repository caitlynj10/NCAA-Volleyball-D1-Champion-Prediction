import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import xgboost as xgb

data = "2021_2025 RS Data.csv"
target = "Tournament Wins" # 1 = Winner, 0 = Loser
TOP_N = 10

df = pd.read_csv(data)
print(f"Loaded {len(df)} team-seasons across {df['Season'].nunique()} seasons.")
print("\nHistorical Champions in Dataset:")
print(df[df[target] == 1][["Season", "Team", "Conference", "RPI"]])

#Feature Engineering
#For now, leaving out home and away game win % until I go through and get
#the data for 2026-2027 season
def engineer_features(data: pd.DataFrame) -> pd.DataFrame:
    """Create domain-specific volleyball efficiency features and avoid raw-volume bias."""
    d = data.copy()
    # Net hitting differential (strongest separator of championship-caliber teams)
    d["Hitting_Margin"] = d["Hitting %"] - d["OPP Hitting %"]
    # Kill conversion rate per swing
    d["Kill_Efficiency"] = d["Kills Per Set"] / d["Attacks Per Set"].replace(0, np.nan)
    # Net serve-receive differential per set
    d["Serve_Receive_Net"] = d["Aces Per Set"] - (d["Serve Errors Per Set"] + d["Receive Errors Per Set"])
    # Home/Away consistency
    #d["Road_Resilience"] = d["% Away Games Won"] * d["Strength of Schedule"]
    return d.fillna(0)

df_feat = engineer_features(df)

FEATURE_COLS = [
    "RPI",
    "Adj. RPI",
    "Strength of Schedule",
    "Win-Loss %",
    #"% Home Games Won",
    #"% Away Games Won",
    "Hitting %",
    "OPP Hitting %",
    "Hitting_Margin",
    "Kill_Efficiency",
    "Attacks Per Set",
    "Kills Per Set",
    "Assists Per Set",
    "Blocks Per Set",
    "Digs Per Set",
    "Aces Per Set",
    "BHE Per Set",
    "Serve Errors Per Set",
    "Receive Errors Per Set",
    "Serve_Receive_Net",
    #"Road_Resilience",
]


#Building models
#Logistic regression
def build_lr_model():
    """Regularized Logistic Regression handles 5-vs-1685 class imbalance without overfitting."""
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(
            class_weight="balanced",
            C=0.25,            # Strong L2 regularization (default) prevents single-season noise
            solver="lbfgs",
            max_iter=1000,
            random_state=42,
        ),
    )

#XGBoost
def compute_pos_weight(y_series: pd.Series) -> float:
    n_pos = int((y_series == 1).sum())
    n_neg = int((y_series == 0).sum())
    return n_neg / max(n_pos, 1)

def build_xgb_model(pos_weight: float) -> xgb.XGBClassifier:
    """Shallow, regularized XGBoost classifier for rare-event sports data."""
    return xgb.XGBClassifier(
        n_estimators=80,
        max_depth=2,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.7,
        reg_lambda=5.0,
        min_child_weight=2,
        scale_pos_weight=pos_weight,
        eval_metric="logloss",
        random_state=42,
    )

#Leave out one season backtesting (2021-2025)
print("\n" + "=" * 75)
print("BACKTEST: LEAVE-ONE-SEASON-OUT CROSS-VALIDATION")
print("=" * 75)

seasons = sorted(df_feat["Season"].unique())
lr_ranks, xgb_ranks = [], []

for test_season in seasons:
    train_df = df_feat[df_feat["Season"] != test_season]
    test_df = df_feat[df_feat["Season"] == test_season].copy()

    # Logistic Regression
    lr_bt = build_lr_model()
    lr_bt.fit(train_df[FEATURE_COLS], train_df[target])
    lr_p = lr_bt.predict_proba(test_df[FEATURE_COLS])[:, 1]
    test_df["LR_Prob"] = lr_p / lr_p.sum()
    test_df["LR_Rank"] = test_df["LR_Prob"].rank(ascending=False, method="min").astype(int)

    # XGBoost
    xgb_bt = build_xgb_model(compute_pos_weight(train_df[target]))
    xgb_bt.fit(train_df[FEATURE_COLS], train_df[target])
    xgb_p = xgb_bt.predict_proba(test_df[FEATURE_COLS])[:, 1]
    test_df["XGB_Prob"] = xgb_p / xgb_p.sum()
    test_df["XGB_Rank"] = test_df["XGB_Prob"].rank(ascending=False, method="min").astype(int)

    champ = test_df[test_df[target] == 1].iloc[0]
    lr_ranks.append(champ["LR_Rank"])
    xgb_ranks.append(champ["XGB_Rank"])

    lr_top3 = ", ".join(
        f"{r['Team']} ({r['LR_Prob']:.1%})"
        for _, r in test_df.sort_values("LR_Prob", ascending=False).head(3).iterrows()
    )
    xgb_top3 = ", ".join(
        f"{r['Team']} ({r['XGB_Prob']:.1%})"
        for _, r in test_df.sort_values("XGB_Prob", ascending=False).head(3).iterrows()
    )

    print(
        f"\n{test_season} | Actual Champ: {champ['Team']} "
        f"(LR Rank: #{champ['LR_Rank']}, XGB Rank: #{champ['XGB_Rank']})"
    )
    print(f"  LR  Top 3: {lr_top3}")
    print(f"  XGB Top 3: {xgb_top3}")

print(
    f"\nMedian Champion Rank -> Logistic Regression: #{int(np.median(lr_ranks))} | "
    f"XGBoost: #{int(np.median(xgb_ranks))}"
)

#Training models
final_lr = build_lr_model()
final_lr.fit(df_feat[FEATURE_COLS], df_feat[target])

final_xgb = build_xgb_model(compute_pos_weight(df_feat[target]))
final_xgb.fit(df_feat[FEATURE_COLS], df_feat[target])

# Extract feature importance for Logistic Regression (Fixed final_model -> final_lr)
coefs = final_lr.named_steps["logisticregression"].coef_[0]
lr_feature_importance = pd.DataFrame({
    "Feature": FEATURE_COLS,
    "Coefficient": coefs,
    "Abs_Impact": np.abs(coefs),
}).sort_values("Abs_Impact", ascending=False)

# Extract feature importance for XGBoost
xgb_feature_importance = pd.DataFrame({
    "Feature": FEATURE_COLS,
    "Gain_Importance": final_xgb.feature_importances_,
}).sort_values("Gain_Importance", ascending=False)

print("\n" + "=" * 65)
print("TOP PREDICTIVE FEATURES — LOGISTIC REGRESSION")
print("=" * 65)
print(lr_feature_importance[["Feature", "Coefficient"]].head(10).to_string(index=False))

print("\n" + "=" * 65)
print("TOP PREDICTIVE FEATURES — XGBOOST (GAIN)")
print("=" * 65)
print(xgb_feature_importance.head(10).to_string(index=False))

#Predict 2026-2027 Champion
future_season = "2026 Season Data.csv"
df_2026 = pd.read_csv(future_season)
df_2026_feat = engineer_features(df_2026)

lr_raw_2026 = final_lr.predict_proba(df_2026_feat[FEATURE_COLS])[:, 1]
xgb_raw_2026 = final_xgb.predict_proba(df_2026_feat[FEATURE_COLS])[:, 1]

predictions_2026 = df_2026_feat[[
    "Team", "Conference", "RPI", "Strength of Schedule",
    "Win-Loss %", "Hitting %", "OPP Hitting %", "Hitting_Margin"
]].copy()

predictions_2026["LR_Prob"] = lr_raw_2026 / lr_raw_2026.sum()
predictions_2026["XGB_Prob"] = xgb_raw_2026 / xgb_raw_2026.sum()
predictions_2026["Ensemble_Prob"] = 0.5 * (predictions_2026["LR_Prob"] + predictions_2026["XGB_Prob"])

#Top contenders for each model
top_lr = (
    predictions_2026.sort_values("LR_Prob", ascending=False)
    .head(TOP_N)
    .reset_index(drop=True)
)
top_lr["Rank"] = top_lr.index + 1

top_xgb = (
    predictions_2026.sort_values("XGB_Prob", ascending=False)
    .head(TOP_N)
    .reset_index(drop=True)
)
top_xgb["Rank"] = top_xgb.index + 1

top_ensemble = (
    predictions_2026.sort_values("Ensemble_Prob", ascending=False)
    .head(TOP_N)
    .reset_index(drop=True)
)
top_ensemble["Rank"] = top_ensemble.index + 1

def format_contenders(df_sub: pd.DataFrame, prob_col: str) -> pd.DataFrame:
    out = df_sub[["Rank", "Team", "Conference", prob_col, "RPI", "Strength of Schedule", "Hitting %", "OPP Hitting %"]].copy()
    out[prob_col] = out[prob_col].map("{:.2%}".format)
    out["RPI"] = out["RPI"].round(1)
    out["Strength of Schedule"] = out["Strength of Schedule"].round(3)
    out["Hitting %"] = out["Hitting %"].round(3)
    out["OPP Hitting %"] = out["OPP Hitting %"].round(3)
    return out

print("\n" + "=" * 75)
print(f"2026-2027 TOP {TOP_N} CONTENDERS — LOGISTIC REGRESSION")
print("=" * 75)
print(format_contenders(top_lr, "LR_Prob").to_string(index=False))

print("\n" + "=" * 75)
print(f"2026-2027 TOP {TOP_N} CONTENDERS — XGBOOST")
print("=" * 75)
print(format_contenders(top_xgb, "XGB_Prob").to_string(index=False))

print("\n" + "=" * 75)
print(f"2026-2027 TOP {TOP_N} CONTENDERS — 50/50 ENSEMBLE")
print("=" * 75)
print(format_contenders(top_ensemble, "Ensemble_Prob").to_string(index=False))

#Plots
seasons = sorted(df_feat["Season"].unique())
plot_data = []

for test_season in seasons:
    train_df = df_feat[df_feat["Season" ] != test_season]
    test_df = df_feat[df_feat["Season" ] == test_season].copy()

    # Logistic Regression Prediction
    lr_model = build_lr_model()
    lr_model.fit(train_df[FEATURE_COLS], train_df[target])
    lr_raw = lr_model.predict_proba(test_df[FEATURE_COLS])[:, 1]
    test_df["LR_Prob"] = lr_raw / lr_raw.sum()

    # XGBoost Prediction
    pos_weight = compute_pos_weight(train_df[target])
    xgb_model = build_xgb_model(pos_weight)
    xgb_model.fit(train_df[FEATURE_COLS], train_df[target])
    xgb_raw = xgb_model.predict_proba(test_df[FEATURE_COLS])[:, 1]
    test_df["XGB_Prob"] = xgb_raw / xgb_raw.sum()

    # Get actual champion
    actual_champ_team = test_df[test_df[target] == 1].iloc[0]["Team"]

    # Get top 3 for LR
    lr_sorted = test_df.sort_values("LR_Prob", ascending=False).reset_index(drop=True)
    lr_sorted["LR_Rank"] = lr_sorted.index + 1
    lr_champ_row = lr_sorted[lr_sorted["Team"] == actual_champ_team].iloc[0]
    lr_top3 = lr_sorted.head(3)[["Team", "LR_Prob", "LR_Rank"]].values.tolist()

    # Get top 3 for XGB
    xgb_sorted = test_df.sort_values("XGB_Prob", ascending=False).reset_index(drop=True)
    xgb_sorted["XGB_Rank"] = xgb_sorted.index + 1
    xgb_champ_row = xgb_sorted[xgb_sorted["Team"] == actual_champ_team].iloc[0]
    xgb_top3 = xgb_sorted.head(3)[["Team", "XGB_Prob", "XGB_Rank"]].values.tolist()

    plot_data.append({
        "Season": test_season,
        "Champ_Team": actual_champ_team,
        "LR_Champ": {"Prob": lr_champ_row["LR_Prob"], "Rank": lr_champ_row["LR_Rank"]},
        "XGB_Champ": {"Prob": xgb_champ_row["XGB_Prob"], "Rank": xgb_champ_row["XGB_Rank"]},
        "LR_Top3": lr_top3,
        "XGB_Top3": xgb_top3
    })

fig, axes = plt.subplots(len(seasons), 1, figsize=(14, 18), sharex=False)
if len(seasons) == 1:
    axes = [axes]

for idx, data_point in enumerate(plot_data):
    ax = axes[idx]
    season = data_point["Season"]
    champ_team = data_point["Champ_Team"]

    bars_data = []

    # LR Section
    seen_lr = set()
    for r_idx, (team, prob, rank) in enumerate(data_point["LR_Top3"]):
        is_champ = (team == champ_team)
        bars_data.append({
            "Label": f"[LR] {team} (#P{rank})",
            "Prob": prob * 100,
            "Color": "#2ca02c" if is_champ else "#1f77b4"
        })
        seen_lr.add(team)
    if champ_team not in seen_lr:
        bars_data.append({
            "Label": f"[LR] {champ_team} (Champ #P{data_point['LR_Champ']['Rank']})",
            "Prob": data_point["LR_Champ"]["Prob"] * 100,
            "Color": "#2ca02c"
        })

    # Divider
    bars_data.append({"Label": " ", "Prob": 0, "Color": "white"})

    # XGB Section
    seen_xgb = set()
    for r_idx, (team, prob, rank) in enumerate(data_point["XGB_Top3"]):
        is_champ = (team == champ_team)
        bars_data.append({
            "Label": f"[XGB] {team} (#P{rank})",
            "Prob": prob * 100,
            "Color": "#d62728" if is_champ else "#ff7f0e"
        })
        seen_xgb.add(team)
    if champ_team not in seen_xgb:
        bars_data.append({
            "Label": f"[XGB] {champ_team} (Champ #P{data_point['XGB_Champ']['Rank']})",
            "Prob": data_point["XGB_Champ"]["Prob"] * 100,
            "Color": "#d62728"
        })

    bars_data = bars_data[::-1]
    labels = [b["Label"] for b in bars_data]
    probs = [b["Prob"] for b in bars_data]
    colors = [b["Color"] for b in bars_data]

    bars = ax.barh(labels, probs, color=colors)
    ax.set_title(f"{season} Season (Actual Champ: {champ_team})", fontsize=12, fontweight="bold")
    ax.set_xlim(0, max(probs) * 1.3)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.tick_params(axis='y', labelsize=10)

    for bar in bars:
        width = bar.get_width()
        if width > 0:
            ax.text(width + 0.15, bar.get_y() + bar.get_height()/2, f"{width:.2f}%",
                    va="center", ha="left", fontsize=9, fontweight="bold")

plt.suptitle("Model Backtest Comparison: Logistic Regression vs XGBoost\n(Actual Champions highlighted in green for LR, red for XGB)", fontsize=14, fontweight="bold", y=1.01)
plt.tight_layout()
plt.show()