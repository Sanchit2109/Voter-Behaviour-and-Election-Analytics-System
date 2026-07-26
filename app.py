"""
Election Analytics — Interactive Dashboard
-----------------------------------------------------
Explore Indian Lok Sabha election results (1962-2019) stored in
election_voter_data.db (table: lok_sabha_winners_1962_2019).

Run with:  streamlit run app.py
"""

import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px

# ============================================================
# Page Config
# ============================================================
st.set_page_config(
    page_title="Election Analytics Dashboard",
    page_icon="🗳️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "election_voter_data.db"
TABLE = "lok_sabha_winners_1962_2019"

# ============================================================
# Global Styling
# ============================================================
st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1300px; }

    .hero {
        background: linear-gradient(120deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        border-radius: 18px;
        padding: 2.2rem 2.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 24px rgba(15, 37, 64, 0.25);
    }
    .hero h1 { color: #ffffff; font-size: 2.1rem; font-weight: 700; margin: 0 0 0.4rem 0; }
    .hero p { color: #cbd5e1; font-size: 1.02rem; margin: 0; }

    .card {
        background: #161b2c;
        border: 1px solid #262e45;
        border-radius: 16px;
        padding: 1.4rem 1.6rem;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.15);
        margin-bottom: 1rem;
    }
    .card h3 { margin-top: 0; font-size: 1.05rem; color: #eaf1fa; }

    .kpi-label { font-size: 0.8rem; color: #8a94a3; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; }
    .kpi-value { font-size: 1.9rem; font-weight: 800; color: #eaf1fa; line-height: 1.2; margin-top: 0.2rem; }

    section[data-testid="stSidebar"] { background: #0f3460; }
    section[data-testid="stSidebar"] * { color: #eaf1fa !important; }
    section[data-testid="stSidebar"] .stMultiSelect label,
    section[data-testid="stSidebar"] .stSelectbox label,
    section[data-testid="stSidebar"] .stSlider label,
    section[data-testid="stSidebar"] .stTextInput label {
        font-weight: 600; font-size: 0.85rem; color: #bcd4ec !important;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# Helper: render a full card in ONE markdown call
# (Streamlit renders each st.markdown() as its own isolated block,
#  so opening/closing a <div> across separate calls does not nest —
#  it leaves an empty styled box. Always build the whole card as one string.)
# ============================================================
def card(inner_html: str):
    st.markdown(f'<div class="card">{inner_html}</div>', unsafe_allow_html=True)


def kpi_card(label: str, value: str):
    st.markdown(
        f'<div class="card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div></div>',
        unsafe_allow_html=True,
    )

# ============================================================
# Data Loading
# ============================================================
@st.cache_data
def load_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(f"SELECT * FROM {TABLE}", conn)
    conn.close()
    return df

try:
    df = load_data()
except Exception as e:
    st.error(f"Could not load `{DB_PATH}`. Make sure it's in the same folder as app.py. ({e})")
    st.stop()

# ============================================================
# Hero
# ============================================================
st.markdown("""
<div class="hero">
    <h1>🗳️ Indian Election Analytics Dashboard</h1>
    <p>Explore Lok Sabha election winners, party performance, and turnout trends from 1962 to 2019.</p>
</div>
""", unsafe_allow_html=True)

# ============================================================
# Sidebar Filters
# ============================================================
st.sidebar.markdown("## 🔍 Filters")

years = sorted(df["year"].dropna().unique().tolist())
year_range = st.sidebar.select_slider(
    "Election years",
    options=years,
    value=(years[0], years[-1]),
)

states = sorted(df["state_clean"].dropna().unique().tolist())
selected_states = st.sidebar.multiselect("State(s)", states, default=[])

selected_parties = st.sidebar.multiselect(
    "Party (type to search)",
    sorted(df["party"].dropna().unique().tolist()),
    default=[],
)

search_term = st.sidebar.text_input("Search constituency or candidate")

# ---- Apply filters ----
mask = (df["year"] >= year_range[0]) & (df["year"] <= year_range[1])
if selected_states:
    mask &= df["state_clean"].isin(selected_states)
if selected_parties:
    mask &= df["party"].isin(selected_parties)
if search_term:
    term = search_term.lower()
    mask &= (
        df["constituency"].str.lower().str.contains(term, na=False)
        | df["winner_name"].str.lower().str.contains(term, na=False)
    )

fdf = df[mask].copy()

st.sidebar.markdown("---")
st.sidebar.caption(f"Showing **{len(fdf):,}** of {len(df):,} records")

# ============================================================
# KPI Row
# ============================================================
k1, k2, k3, k4 = st.columns(4)
with k1:
    kpi_card("Elections Covered", f'{fdf["year"].nunique()}')
with k2:
    kpi_card("Constituencies", f'{fdf["constituency"].nunique():,}')
with k3:
    kpi_card("Parties", f'{fdf["party"].nunique():,}')
with k4:
    avg_turnout = fdf["turnout_pct"].mean()
    kpi_card("Avg. Turnout", f"{avg_turnout:.1f}%" if pd.notna(avg_turnout) else "—")

# ============================================================
# Tabs
# ============================================================
tab1, tab2, tab3, tab4 = st.tabs(["📈 Party Performance", "🗺️ State Explorer", "📊 Turnout & Margin", "📄 Raw Data"])

# ---- Tab 1: Party Performance ----
with tab1:
    card('<h3>Seats Won Per Election</h3>')
    seat_trend = fdf.groupby(["year", "party"]).size().reset_index(name="seats")
    leading_parties = fdf["party"].value_counts().head(10).index.tolist()
    trend_top = seat_trend[seat_trend["party"].isin(leading_parties)]
    if not trend_top.empty:
        fig = px.line(
            trend_top, x="year", y="seats", color="party", markers=True,
            labels={"seats": "Seats Won", "year": "Election Year", "party": "Party"},
        )
        fig.update_layout(
            height=450, legend=dict(orientation="h", yanchor="bottom", y=-0.4),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#cbd5e1",
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data for the selected filters.")

    card('<h3>Total Seats Won (Selected Range)</h3>')
    total_seats = fdf["party"].value_counts().head(15).reset_index()
    total_seats.columns = ["party", "seats"]
    if not total_seats.empty:
        fig2 = px.bar(
            total_seats.sort_values("seats"), x="seats", y="party", orientation="h",
            labels={"seats": "Seats Won", "party": "Party"},
            color="seats", color_continuous_scale="Blues",
        )
        fig2.update_layout(
            height=450, coloraxis_showscale=False,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#cbd5e1",
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No data for the selected filters.")

# ---- Tab 2: State Explorer ----
with tab2:
    card('<h3>Seats Won by State</h3>')
    state_seats = fdf["state_clean"].value_counts().reset_index()
    state_seats.columns = ["state", "seats"]
    if not state_seats.empty:
        fig3 = px.bar(
            state_seats.sort_values("seats", ascending=True).tail(25),
            x="seats", y="state", orientation="h",
            labels={"seats": "Total Winning Seats (all years, filtered)", "state": "State"},
            color="seats", color_continuous_scale="Greens",
        )
        fig3.update_layout(
            height=650, coloraxis_showscale=False,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#cbd5e1",
        )
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("No data for the selected filters.")

    card('<h3>Dominant Party by State (most seats, selected range)</h3>')
    if not fdf.empty:
        dom = (
            fdf.groupby(["state_clean", "party"]).size().reset_index(name="seats")
            .sort_values("seats", ascending=False)
            .drop_duplicates(subset="state_clean")
            .sort_values("state_clean")
        )
        st.dataframe(
            dom.rename(columns={"state_clean": "State", "party": "Leading Party", "seats": "Seats Won"}),
            use_container_width=True, hide_index=True,
        )
    else:
        st.info("No data for the selected filters.")

# ---- Tab 3: Turnout & Margin ----
with tab3:
    c1, c2 = st.columns(2)
    with c1:
        card('<h3>Average Turnout Over Time</h3>')
        turnout_trend = fdf.groupby("year")["turnout_pct"].mean().reset_index()
        if not turnout_trend.empty:
            fig4 = px.line(turnout_trend, x="year", y="turnout_pct", markers=True,
                            labels={"turnout_pct": "Avg. Turnout (%)", "year": "Election Year"})
            fig4.update_traces(line_color="#4f8fd9")
            fig4.update_layout(
                height=400,
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#cbd5e1",
            )
            st.plotly_chart(fig4, use_container_width=True)
        else:
            st.info("No data for the selected filters.")

    with c2:
        card('<h3>Winning Margin Distribution (%)</h3>')
        if fdf["margin_pct"].notna().any():
            fig5 = px.histogram(fdf, x="margin_pct", nbins=40,
                                 labels={"margin_pct": "Winning Margin (%)"})
            fig5.update_traces(marker_color="#FF9933")
            fig5.update_layout(
                height=400,
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#cbd5e1",
            )
            st.plotly_chart(fig5, use_container_width=True)
        else:
            st.info("No data for the selected filters.")

    card('<h3>Closest Contests (Smallest Margin %)</h3>')
    closest = fdf.dropna(subset=["margin_pct"]).nsmallest(15, "margin_pct")[
        ["year", "state_clean", "constituency", "winner_name", "party", "margin", "margin_pct"]
    ]
    st.dataframe(
        closest.rename(columns={
            "year": "Year", "state_clean": "State", "constituency": "Constituency",
            "winner_name": "Winner", "party": "Party", "margin": "Margin (votes)", "margin_pct": "Margin (%)"
        }),
        use_container_width=True, hide_index=True,
    )

# ---- Tab 4: Raw Data ----
with tab4:
    card('<h3>Filtered Records</h3>')
    st.dataframe(fdf, use_container_width=True, hide_index=True)
    csv = fdf.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download filtered data as CSV", csv, "election_data_filtered.csv", "text/csv")