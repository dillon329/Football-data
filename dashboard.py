import pandas as pd
import streamlit as st

st.set_page_config(page_title="PL Stats 2025-26", page_icon="⚽", layout="wide")

# ── Data ──────────────────────────────────────────────────────────────────────

@st.cache_data
def load_data():
    df = pd.read_csv("pl_players.csv")
    df["pos_primary"] = df["pos"].str.split(",").str[0]
    numeric = ["MP", "Min", "90s", "Gls", "Ast", "G+A", "Sh", "SoT",
               "SoT%", "xG", "xA", "npxG", "KP", "CrdY", "CrdR"]
    df[numeric] = df[numeric].apply(pd.to_numeric, errors="coerce")
    return df


df = load_data()

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## PL Stats 2025-26")
    st.caption("FBref · Understat")
    st.divider()

    all_teams = sorted(df["team"].dropna().unique())
    teams = st.multiselect("Club", all_teams, default=all_teams)

    positions = st.multiselect("Position", ["FW", "MF", "DF", "GK"],
                               default=["FW", "MF", "DF", "GK"])

    min_min = st.slider("Min minutes played", 0, int(df["Min"].max()), 270, 90)

fdf = df[
    df["team"].isin(teams) &
    df["pos_primary"].isin(positions) &
    (df["Min"] >= min_min)
].copy()

# ── Per-90 toggle ─────────────────────────────────────────────────────────────

mode = st.radio("Stats mode", ["Total", "Per 90"], horizontal=True, label_visibility="collapsed")
per90 = mode == "Per 90"

st.divider()

# ── Build display table ───────────────────────────────────────────────────────

rate_cols = ["Gls", "Ast", "G+A", "xG", "xA", "npxG", "KP", "Sh", "SoT"]

tdf = fdf[["player", "team", "pos", "Min", "90s", "MP",
           "Gls", "Ast", "G+A", "xG", "xA", "npxG", "KP",
           "Sh", "SoT", "SoT%", "CrdY", "CrdR"]].copy()

if per90:
    for col in rate_cols:
        tdf[col] = (tdf[col] / tdf["90s"]).round(2)
    tdf = tdf.drop(columns=["Min", "MP"])
    tdf = tdf.rename(columns={"90s": "90s played"})
    sort_col = "xG"
    col_order = ["player", "team", "pos", "90s played",
                 "Gls", "Ast", "G+A", "xG", "xA", "npxG", "KP",
                 "Sh", "SoT", "SoT%", "CrdY", "CrdR"]
else:
    tdf[rate_cols] = tdf[rate_cols].round(1)
    sort_col = "xG"
    col_order = ["player", "team", "pos", "Min", "MP",
                 "Gls", "Ast", "G+A", "xG", "xA", "npxG", "KP",
                 "Sh", "SoT", "SoT%", "CrdY", "CrdR"]

tdf = tdf[col_order].sort_values(sort_col, ascending=False, na_position="last").reset_index(drop=True)

# ── KPI strip ─────────────────────────────────────────────────────────────────

c1, c2, c3, c4, c5 = st.columns(5)
top_g  = fdf.loc[fdf["Gls"].idxmax()]
top_a  = fdf.loc[fdf["Ast"].idxmax()]
top_xg = fdf.dropna(subset=["xG"]).loc[fdf.dropna(subset=["xG"])["xG"].idxmax()]
top_kp = fdf.dropna(subset=["KP"]).loc[fdf.dropna(subset=["KP"])["KP"].idxmax()]

c1.metric("Players shown", len(fdf))
c2.metric("Top scorer",    f"{top_g['player']} ({int(top_g['Gls'])})")
c3.metric("Top assister",  f"{top_a['player']} ({int(top_a['Ast'])})")
c4.metric("Top xG",        f"{top_xg['player']} ({top_xg['xG']:.1f})")
c5.metric("Most key passes", f"{top_kp['player']} ({int(top_kp['KP'])})")

st.divider()

# ── Table ─────────────────────────────────────────────────────────────────────

label = "per 90" if per90 else "totals"
st.markdown(f"**{len(tdf)} players** · {label} · sorted by xG")

st.dataframe(
    tdf,
    width="stretch",
    height=600,
    column_config={
        "player":     st.column_config.TextColumn("Player"),
        "team":       st.column_config.TextColumn("Club"),
        "pos":        st.column_config.TextColumn("Pos", width="small"),
        "Min":        st.column_config.NumberColumn("Min", format="%d"),
        "90s played": st.column_config.NumberColumn("90s", format="%.1f"),
        "MP":         st.column_config.NumberColumn("MP",  format="%d"),
        "Gls":        st.column_config.NumberColumn("Gls", format="%.1f" if per90 else "%d"),
        "Ast":        st.column_config.NumberColumn("Ast", format="%.1f" if per90 else "%d"),
        "G+A":        st.column_config.NumberColumn("G+A", format="%.1f" if per90 else "%d"),
        "xG":         st.column_config.NumberColumn("xG",  format="%.2f"),
        "xA":         st.column_config.NumberColumn("xA",  format="%.2f"),
        "npxG":       st.column_config.NumberColumn("npxG", format="%.2f"),
        "KP":         st.column_config.NumberColumn("Key Passes", format="%.1f" if per90 else "%d"),
        "Sh":         st.column_config.NumberColumn("Shots", format="%.1f" if per90 else "%d"),
        "SoT":        st.column_config.NumberColumn("SoT",  format="%.1f" if per90 else "%d"),
        "SoT%":       st.column_config.NumberColumn("SoT%", format="%.1f"),
        "CrdY":       st.column_config.NumberColumn("YC",   format="%.1f" if per90 else "%d"),
        "CrdR":       st.column_config.NumberColumn("RC",   format="%.1f" if per90 else "%d"),
    },
)
