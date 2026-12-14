import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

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
def build_model():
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

#Leave out one season backtesting (2021-2025)
print("\n" + "=" * 65)
print("BACKTEST: LEAVE-ONE-SEASON-OUT CROSS-VALIDATION")
print("=" * 65)

seasons = sorted(df_feat["Season"].unique())
backtest_results = []

for test_season in seasons:
    train_df = df_feat[df_feat["Season"] != test_season]
    test_df = df_feat[df_feat["Season"] == test_season].copy()

    model = build_model()
    model.fit(train_df[FEATURE_COLS], train_df[target])

    # Raw probability -> normalize within each tournament field so season probs sum to 100%
    raw_probs = model.predict_proba(test_df[FEATURE_COLS])[:, 1]
    test_df["Champ_Prob"] = raw_probs / raw_probs.sum()
    test_df = test_df.sort_values("Champ_Prob", ascending=False).reset_index(drop=True)
    test_df["Predicted_Rank"] = test_df.index + 1

    actual_champ = test_df[test_df[target] == 1].iloc[0]
    top3 = ", ".join(
        f"{r['Team']} ({r['Champ_Prob']:.1%})" for _, r in test_df.head(3).iterrows()
    )
    print(
        f"{test_season} | Actual: {actual_champ['Team']:<12} | "
        f"Model Rank: #{actual_champ['Predicted_Rank']:<2} ({actual_champ['Champ_Prob']:.1%}) | "
        f"Top 3: {top3}"
    )
    backtest_results.append(actual_champ["Predicted_Rank"])

print(f"\nMedian Champion Rank across 338 D1 teams: #{int(np.median(backtest_results))}")

#Training models
final_model = build_model()
final_model.fit(df_feat[FEATURE_COLS], df_feat[target])

# Extract feature importance (standardized log-odds coefficients)
coefs = final_model.named_steps["logisticregression"].coef_[0]
feature_importance = pd.DataFrame({
    "Feature": FEATURE_COLS,
    "Coefficient": coefs,
    "Abs_Impact": np.abs(coefs),
}).sort_values("Abs_Impact", ascending=False)

print("\n" + "=" * 65)
print("TOP PREDICTIVE FEATURES (STANDARDIZED COEFFICIENTS)")
print("=" * 65)
print(feature_importance[["Feature", "Coefficient"]].head(10).to_string(index=False))

#Predict 2026-2027 Champion
future_season = "C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction/2026-2027/2026 Season Data.csv"

df_2026 = pd.read_csv(future_season)
df_2026_feat = engineer_features(df_2026)
raw_2026 = final_model.predict_proba(df_2026_feat[FEATURE_COLS])[:, 1]
df_2026_feat["Win_Probability"] = raw_2026 / raw_2026.sum()
predictions_2026 = (
    df_2026_feat[["Team", "Conference", "Win_Probability", "RPI", "Strength of Schedule", "Hitting %", "OPP Hitting %"]]
    .sort_values("Win_Probability", ascending=False)
    .reset_index(drop=True)
)
predictions_2026["Rank"] = predictions_2026.index + 1

print("\n" + "=" * 65)
print("2026-2027 NCAA D1 WOMEN'S VOLLEYBALL CHAMPIONSHIP PREDICTIONS (TOP 15)")
print("=" * 65)
display_df = predictions_2026.head(15).copy()
display_df["Win_Probability"] = display_df["Win_Probability"].map("{:.2%}".format)
display_df["RPI"] = display_df["RPI"].round(1)
display_df["Strength of Schedule"] = display_df["Strength of Schedule"].round(3)
display_df["Hitting %"] = display_df["Hitting %"].round(3)
display_df["OPP Hitting %"] = display_df["OPP Hitting %"].round(3)
print(display_df[["Rank", "Team", "Conference", "Win_Probability", "RPI", "Strength of Schedule", "Hitting %", "OPP Hitting %"]].to_string(index=False))

#Plots

#Top 10 Contenders for 2026-2027
top10 = predictions_2026.head(10).iloc[::-1]
plt.barh(top10["Team"], top10["Win_Probability"] * 100, color="#1f77b4")
plt.xlabel("Implied Championship Probability (%)")
plt.title("2026-2027 Projected Title Contenders (Top 10)")
for i, v in enumerate(top10["Win_Probability"] * 100):
    plt.text(v + 0.15, i, f"{v:.1f}%", va="center", fontsize=9)
plt.xlim(0, top10["Win_Probability"].max() * 118)

plt.show()

#Top 10 important metrics
top_imp = feature_importance.head(10).iloc[::-1]
colors = ["#2ca02c" if c > 0 else "#d62728" for c in top_imp["Coefficient"]]
plt.barh(top_imp["Feature"], top_imp["Coefficient"], color=colors)
plt.axvline(0, color="black", linewidth=0.8)
plt.xlabel("Standardized Log-Odds Impact (+ Helps Title Odds, - Hurts)")
plt.title("Key Drivers of NCAA Championship Winners")

plt.show()

seasons = sorted(df_feat["Season"].unique())
plot_data = []

for test_season in seasons:
    train_df = df_feat[df_feat["Season"] != test_season]
    test_df = df_feat[df_feat["Season"] == test_season].copy()

    # Use Logistic Regression model matching the requested block
    model = build_model()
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

plt.suptitle("Logistic Regression Backtest: Actual Champion vs Top 3 Predicted Contenders (Horizontal Layout)", fontsize=14, fontweight="bold", y=1.05)
plt.tight_layout()
plt.show()