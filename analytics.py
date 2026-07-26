"""
Election Analytics — Combined Analysis Script
-----------------------------------------------------
Runs party performance, state/constituency, and turnout & margin analysis
on the Lok Sabha election dataset (election_voter_data.db) and saves
charts + a markdown summary report.

Run with:  python analytics.py
Outputs go to: ./analytics_output/
"""

import os
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

# ============================================================
# Config
# ============================================================
DB_PATH = "election_voter_data.db"
TABLE = "lok_sabha_winners_1962_2019"
OUTPUT_DIR = "analytics_output"
TOP_N_PARTIES = 10

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#dfe3e8",
    "axes.grid": True,
    "grid.color": "#eef1f5",
    "font.size": 10,
})

COLORS = {"saffron": "#FF9933", "green": "#138808", "navy": "#0f3460", "red": "#e74c3c"}


def load_data():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"Database not found: {DB_PATH}. Run this script from the folder containing it.")
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(f"SELECT * FROM {TABLE}", conn)
    conn.close()
    return df


# ============================================================
# 1. Party Performance Over Time
# ============================================================
def analyze_party_performance(df, outdir):
    print("\n=== Party Performance Over Time ===")

    total_seats = df["party"].value_counts()
    top_parties = total_seats.head(TOP_N_PARTIES)
    print(f"Top {TOP_N_PARTIES} parties by total seats won (1962-2019):")
    print(top_parties.to_string())

    # --- Chart 1: Seats trend over time for top parties ---
    seat_trend = df.groupby(["year", "party"]).size().reset_index(name="seats")
    trend_top = seat_trend[seat_trend["party"].isin(top_parties.index)]

    fig, ax = plt.subplots(figsize=(11, 6))
    for party, grp in trend_top.groupby("party"):
        grp = grp.sort_values("year")
        ax.plot(grp["year"], grp["seats"], marker="o", label=party, linewidth=1.8)
    ax.set_title(f"Seats Won Per Election — Top {TOP_N_PARTIES} Parties", fontweight="bold")
    ax.set_xlabel("Election Year")
    ax.set_ylabel("Seats Won")
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "01_party_seats_trend.png"), dpi=150)
    plt.close(fig)

    # --- Chart 2: Total seats won (bar) ---
    fig, ax = plt.subplots(figsize=(9, 6))
    top_parties.sort_values().plot(kind="barh", ax=ax, color=COLORS["navy"])
    ax.set_title(f"Total Seats Won (1962-2019) — Top {TOP_N_PARTIES} Parties", fontweight="bold")
    ax.set_xlabel("Total Seats Won")
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "02_party_total_seats.png"), dpi=150)
    plt.close(fig)

    return top_parties


# ============================================================
# 2. State / Constituency Deep Dive
# ============================================================
def analyze_state_constituency(df, outdir):
    print("\n=== State / Constituency Analysis ===")

    state_seats = df["state_clean"].value_counts()
    print("Top 10 states by number of Lok Sabha seats contested (all years):")
    print(state_seats.head(10).to_string())

    # --- Chart 3: Seats by state ---
    fig, ax = plt.subplots(figsize=(9, 10))
    state_seats.sort_values().tail(25).plot(kind="barh", ax=ax, color=COLORS["green"])
    ax.set_title("Total Winning Seats by State (Top 25, All Years)", fontweight="bold")
    ax.set_xlabel("Seats")
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "03_seats_by_state.png"), dpi=150)
    plt.close(fig)

    # --- Dominant party per state ---
    dom = (
        df.groupby(["state_clean", "party"]).size().reset_index(name="seats")
        .sort_values("seats", ascending=False)
        .drop_duplicates(subset="state_clean")
        .sort_values("state_clean")
    )
    dom_path = os.path.join(outdir, "dominant_party_by_state.csv")
    dom.to_csv(dom_path, index=False)
    print(f"Saved dominant party per state to {dom_path}")

    # --- Most contested / most re-won constituencies by a single party ---
    party_wins_per_constituency = (
        df.groupby(["constituency", "party"]).size().reset_index(name="wins")
        .sort_values("wins", ascending=False)
    )
    top_strongholds = party_wins_per_constituency.head(15)
    print("\nTop 15 party strongholds (most wins by one party in one constituency, 1962-2019):")
    print(top_strongholds.to_string(index=False))
    top_strongholds.to_csv(os.path.join(outdir, "party_strongholds.csv"), index=False)

    return state_seats, dom


# ============================================================
# 3. Turnout & Margin Analysis
# ============================================================
def analyze_turnout_margin(df, outdir):
    print("\n=== Turnout & Margin Analysis ===")

    turnout_trend = df.groupby("year")["turnout_pct"].mean().dropna()
    print("Average turnout (%) by year:")
    print(turnout_trend.round(2).to_string())

    # --- Chart 4: Turnout trend ---
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(turnout_trend.index, turnout_trend.values, marker="o", color=COLORS["navy"], linewidth=2)
    ax.set_title("Average Voter Turnout Over Time", fontweight="bold")
    ax.set_xlabel("Election Year")
    ax.set_ylabel("Avg. Turnout (%)")
    ax.yaxis.set_major_formatter(mticker.PercentFormatter(xmax=100))
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "04_turnout_trend.png"), dpi=150)
    plt.close(fig)

    # --- Chart 5: Margin distribution ---
    fig, ax = plt.subplots(figsize=(9, 5))
    df["margin_pct"].dropna().plot(kind="hist", bins=40, ax=ax, color=COLORS["saffron"], edgecolor="white")
    ax.set_title("Distribution of Winning Margins (%)", fontweight="bold")
    ax.set_xlabel("Winning Margin (%)")
    ax.set_ylabel("Number of Constituency-Elections")
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "05_margin_distribution.png"), dpi=150)
    plt.close(fig)

    # --- Closest contests ---
    closest = df.dropna(subset=["margin_pct"]).nsmallest(15, "margin_pct")[
        ["year", "state_clean", "constituency", "winner_name", "party", "margin", "margin_pct"]
    ]
    print("\n15 closest contests (smallest winning margin %):")
    print(closest.to_string(index=False))
    closest.to_csv(os.path.join(outdir, "closest_contests.csv"), index=False)

    # --- Landslide wins ---
    landslides = df.dropna(subset=["margin_pct"]).nlargest(15, "margin_pct")[
        ["year", "state_clean", "constituency", "winner_name", "party", "margin", "margin_pct"]
    ]
    print("\n15 biggest landslide wins (largest winning margin %):")
    print(landslides.to_string(index=False))
    landslides.to_csv(os.path.join(outdir, "landslide_wins.csv"), index=False)

    return turnout_trend, closest, landslides


# ============================================================
# 4. Markdown Summary Report
# ============================================================
def write_report(df, top_parties, state_seats, turnout_trend, closest, landslides, outdir):
    report_path = os.path.join(outdir, "ANALYTICS_REPORT.md")
    with open(report_path, "w") as f:
        f.write("# Election Analytics Report\n\n")
        f.write(f"Dataset: `{TABLE}` — {len(df):,} constituency-election winner records, "
                f"{int(df['year'].min())}–{int(df['year'].max())}.\n\n")

        f.write("## Party Performance\n\n")
        f.write(f"Top {TOP_N_PARTIES} parties by total seats won:\n\n")
        f.write("| Party | Seats Won |\n|---|---|\n")
        for party, seats in top_parties.items():
            f.write(f"| {party} | {seats} |\n")
        f.write("\n![Party seat trend](01_party_seats_trend.png)\n")
        f.write("\n![Total seats by party](02_party_total_seats.png)\n\n")

        f.write("## State / Constituency\n\n")
        f.write("Top 10 states by total seats (all years):\n\n")
        f.write("| State | Seats |\n|---|---|\n")
        for state, seats in state_seats.head(10).items():
            f.write(f"| {state} | {seats} |\n")
        f.write("\n![Seats by state](03_seats_by_state.png)\n\n")
        f.write("Full dominant-party-by-state breakdown: see `dominant_party_by_state.csv`.\n")
        f.write("Strongest party-constituency pairings: see `party_strongholds.csv`.\n\n")

        f.write("## Turnout & Margin\n\n")
        f.write(f"Turnout ranged from {turnout_trend.min():.1f}% to {turnout_trend.max():.1f}% "
                f"across the covered elections.\n\n")
        f.write("![Turnout trend](04_turnout_trend.png)\n")
        f.write("![Margin distribution](05_margin_distribution.png)\n\n")
        f.write("Closest contests: see `closest_contests.csv`. Biggest landslides: see `landslide_wins.csv`.\n")

    print(f"\nSaved summary report to {report_path}")


# ============================================================
# Main
# ============================================================
def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df = load_data()
    print(f"Loaded {len(df):,} records from {DB_PATH} ({TABLE}).")

    top_parties = analyze_party_performance(df, OUTPUT_DIR)
    state_seats, dom = analyze_state_constituency(df, OUTPUT_DIR)
    turnout_trend, closest, landslides = analyze_turnout_margin(df, OUTPUT_DIR)

    write_report(df, top_parties, state_seats, turnout_trend, closest, landslides, OUTPUT_DIR)
    print(f"\nAll charts and CSVs saved to ./{OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
