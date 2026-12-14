import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import xgboost as xgb

data = "2021_2025 RS Data.csv"
target = "Tournament Wins"  # 1 = Winner, 0 = Loser
TOP_N = 10                  # Number of top contenders to show per model

df = pd.read_csv(data)
print(f"Loaded {len(df)} team-seasons across {df['Season'].nunique()} seasons.")
print("\nHistorical Champions in Dataset:")
print(df[df[target] == 1][["Season", "Team", "Conference", "RPI"]])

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
    # d["Road_Resilience"] = d["% Away Games Won"] * d["Strength of Schedule"]
    return d.fillna(0)

df_feat = engineer_features(df)

FEATURE_COLS = [
    "RPI",
    "Adj. RPI",
    "Strength of Schedule",
    "Win-Loss %",
    # "% Home Games Won",
    # "% Away Games Won",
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
    # "Road_Resilience",
]

#Model Building
def build_xgb_model(pos_weight: float) -> xgb.XGBClassifier:
    """Shallow, L2-regularized XGBoost classifier suited for rare-event sports data."""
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

def compute_pos_weight(y_series: pd.Series) -> float:
    n_pos = int((y_series == 1).sum())
    n_neg = int((y_series == 0).sum())
    return n_neg / max(n_pos, 1)

print("\n" + "=" * 68)
print("XGBOOST BACKTEST: LEAVE-ONE-SEASON-OUT CROSS-VALIDATION")
print("=" * 68)

seasons = sorted(df_feat["Season"].unique())
backtest_ranks = []

for test_season in seasons:
    train_df = df_feat[df_feat["Season"] != test_season]
    test_df = df_feat[df_feat["Season"] == test_season].copy()

    pos_weight = compute_pos_weight(train_df[target])
    model = build_xgb_model(pos_weight)
    model.fit(train_df[FEATURE_COLS], train_df[target])

    raw_probs = model.predict_proba(test_df[FEATURE_COLS])[:, 1]
    test_df["Champ_Prob"] = raw_probs / raw_probs.sum()
    test_df = test_df.sort_values("Champ_Prob", ascending=False).reset_index(drop=True)
    test_df["Predicted_Rank"] = test_df.index + 1

    actual_champ = test_df[test_df[target] == 1].iloc[0]
    backtest_ranks.append(actual_champ["Predicted_Rank"])
    top3 = ", ".join(
        f"{r['Team']} ({r['Champ_Prob']:.1%})" for _, r in test_df.head(3).iterrows()
    )
    print(
        f"{test_season} | Actual: {actual_champ['Team']:<10} | "
        f"XGB Rank: #{actual_champ['Predicted_Rank']:<3} ({actual_champ['Champ_Prob']:.1%}) | "
        f"Top 3: {top3}"
    )

print(f"\nMedian Champion Rank: #{int(np.median(backtest_ranks))}")

#Train data
full_pos_weight = compute_pos_weight(df_feat[target])
final_xgb_model = build_xgb_model(full_pos_weight)
final_xgb_model.fit(df_feat[FEATURE_COLS], df_feat[target])

xgb_importance = pd.DataFrame({
    "Feature": FEATURE_COLS,
    "Gain_Importance": final_xgb_model.feature_importances_,
}).sort_values("Gain_Importance", ascending=False)

print("\n" + "=" * 68)
print("TOP XGBOOST FEATURES (BY SPLIT GAIN IMPORTANCE)")
print("=" * 68)
print(xgb_importance.head(10).to_string(index=False))

#Predict 2026-2027 Winner
future_season = "C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction/2026-2027/2026 Season Data.csv"
df_2026 = pd.read_csv(future_season)
df_2026_feat = engineer_features(df_2026)
raw_2026_xgb = final_xgb_model.predict_proba(df_2026_feat[FEATURE_COLS])[:, 1]
df_2026_feat["XGB_Win_Prob"] = raw_2026_xgb / raw_2026_xgb.sum()

predictions_2026_xgb = (
    df_2026_feat[[
        "Team", "Conference", "XGB_Win_Prob", "RPI",
        "Strength of Schedule", "Hitting %", "OPP Hitting %",
    ]]
    .sort_values("XGB_Win_Prob", ascending=False)
    .reset_index(drop=True)
)
predictions_2026_xgb["Rank"] = predictions_2026_xgb.index + 1

print("\n" + "=" * 68)
print("2026-2027 XGBOOST CHAMPIONSHIP PREDICTIONS (TOP 15)")
print("=" * 68)
disp_xgb = predictions_2026_xgb.head(15).copy()
disp_xgb["XGB_Win_Prob"] = disp_xgb["XGB_Win_Prob"].map("{:.2%}".format)
disp_xgb["RPI"] = disp_xgb["RPI"].round(1)
disp_xgb["Strength of Schedule"] = disp_xgb["Strength of Schedule"].round(3)
disp_xgb["Hitting %"] = disp_xgb["Hitting %"].round(3)
disp_xgb["OPP Hitting %"] = disp_xgb["OPP Hitting %"].round(3)
print(disp_xgb.to_string(index=False))

#Plots

#Top 10 Contenders for 2026-2027
top_10 = predictions_2026_xgb.head(10).iloc[::-1]
plt.barh(top_10["Team"], top_10["XGB_Win_Prob"] * 100, color="#1f77b4")
plt.xlabel("Implied Championship Probability (%)")
plt.title("2026-2027 Projected Title Contenders (Top 10)")
for i, v in enumerate(top_10["XGB_Win_Prob"] * 100):
    plt.text(v + 0.15, i, f"{v:.1f}%", va="center", fontsize=9)
plt.xlim(0, top_10["XGB_Win_Prob"].max() * 118)

plt.show()

#Top 10 important metrics
top_imp_xgb = xgb_importance.head(10).iloc[::-1]
colors = ["#2ca02c" if c > 0 else "#d62728" for c in top_imp_xgb["Gain_Importance"]]
plt.barh(top_imp_xgb["Feature"], top_imp_xgb["Gain_Importance"], color=colors)
plt.axvline(0, color="black", linewidth=0.8)
plt.xlabel("Standardized Log-Odds Impact (+ Helps Title Odds, - Hurts)")
plt.title("Key Drivers of NCAA Championship Winners")

plt.show()

seasons = sorted(df_feat["Season"].unique())
plot_data = []

for test_season in seasons:
    train_df = df_feat[df_feat["Season"] != test_season]
    test_df = df_feat[df_feat["Season"] == test_season].copy()

    # Use XGBoost model with class weights
    pos_weight = compute_pos_weight(train_df[target])
    model = build_xgb_model(pos_weight)
    model.fit(train_df[FEATURE_COLS], train_df[target])

    # Raw probability -> normalize within each tournament field so season probs sum to 100%
    raw_probs = model.predict_proba(test_df[FEATURE_COLS])[:, 1]
    test_df["Champ_Prob"] = raw_probs / raw_probs.sum()
    test_df = test_df.sort_values("Champ_Prob", ascending=False).reset_index(drop=True)
    test_df["Predicted_Rank"] = test_df.index + 1

    # Actual champion
    actual_champ = test_df[test_df[target] == 1].iloc[0]

    # Top 3 teams
    top3_teams = test_df.head(3)[["Team", "Champ_Prob"]].values.tolist()

    plot_data.append({
        "Season": test_season,
        "Champ": {"Team": actual_champ["Team"], "Prob": actual_champ["Champ_Prob"], "Rank": actual_champ["Predicted_Rank"]},
        "Top3": top3_teams
    })

# Rearrange the subplots horizontally (1 row, 5 columns) with a wider overall figure
fig, axes = plt.subplots(1, len(seasons), figsize=(20, 5), sharey=False)
if len(seasons) == 1:
    axes = [axes]

for idx, data_point in enumerate(plot_data):
    ax = axes[idx]
    season = data_point["Season"]
    champ = data_point["Champ"]
    top3 = data_point["Top3"]

    bars_data = []
    seen_teams = set()

    # Add top 3 contenders
    for rank, (team, prob) in enumerate(top3):
        label = f"{team} (Rank #{rank+1})"
        is_champ = (team == champ["Team"])
        bars_data.append({
            "Label": label,
            "Prob": prob * 100,
            "Color": "#2ca02c" if is_champ else "#1f77b4"
        })
        seen_teams.add(team)

    # If the actual champion is not in the top 3, add them
    if champ["Team"] not in seen_teams:
        label = f"{champ['Team']} (Actual Champ, Rank #{champ['Rank']})"
        bars_data.append({
            "Label": label,
            "Prob": champ["Prob"] * 100,
            "Color": "#2ca02c"
        })

    # Reverse order for a clean top-to-bottom layout
    bars_data = bars_data[::-1]
    labels = [b["Label"] for b in bars_data]
    probs = [b["Prob"] for b in bars_data]
    colors = [b["Color"] for b in bars_data]

    bars = ax.barh(labels, probs, color=colors)
    ax.set_title(f"{season}", fontsize=12, fontweight="bold")
    ax.set_xlim(0, max(probs) * 1.35)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.tick_params(axis='y', labelsize=9)

    for bar in bars:
        width = bar.get_width()
        ax.text(width + 0.15, bar.get_y() + bar.get_height()/2, f"{width:.2f}%",
                va="center", ha="left", fontsize=9, fontweight="bold")

plt.suptitle("XGBoost Backtest: Actual Champion vs Top 3 Predicted Contenders (Horizontal Layout)", fontsize=14, fontweight="bold", y=1.05)
plt.tight_layout()
plt.show()