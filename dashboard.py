import pandas as pd
import streamlit as st

NATION_NAMES = {
    "ALB": "Albania", "ALG": "Algeria", "ANG": "Angola", "ARG": "Argentina",
    "ARM": "Armenia", "AUS": "Australia", "AUT": "Austria", "BDI": "Burundi",
    "BEL": "Belgium", "BEN": "Benin", "BFA": "Burkina Faso", "BIH": "Bosnia & Herzegovina",
    "BRA": "Brazil", "BRB": "Barbados", "BUL": "Bulgaria", "CAN": "Canada",
    "CGO": "Congo", "CHI": "Chile", "CIV": "Côte d'Ivoire", "CMR": "Cameroon",
    "COD": "DR Congo", "COL": "Colombia", "COM": "Comoros", "CPV": "Cape Verde",
    "CRO": "Croatia", "CTA": "Central African Republic", "CYP": "Cyprus",
    "CZE": "Czech Republic", "DEN": "Denmark", "DOM": "Dominican Republic",
    "ECU": "Ecuador", "EGY": "Egypt", "ENG": "England", "EQG": "Equatorial Guinea",
    "ESP": "Spain", "EST": "Estonia", "FIN": "Finland", "FRA": "France",
    "FRO": "Faroe Islands", "GAB": "Gabon", "GAM": "Gambia", "GEO": "Georgia",
    "GER": "Germany", "GHA": "Ghana", "GLP": "Guadeloupe", "GNB": "Guinea-Bissau",
    "GRE": "Greece", "GUF": "French Guiana", "GUI": "Guinea", "HAI": "Haiti",
    "HON": "Honduras", "HUN": "Hungary", "IDN": "Indonesia", "IRL": "Ireland",
    "ISL": "Iceland", "ISR": "Israel", "ITA": "Italy", "JAM": "Jamaica",
    "JOR": "Jordan", "JPN": "Japan", "KEN": "Kenya", "KOR": "South Korea",
    "KSA": "Saudi Arabia", "KVX": "Kosovo", "LBY": "Libya", "LTU": "Lithuania",
    "LUX": "Luxembourg", "LVA": "Latvia", "MAD": "Madagascar", "MAR": "Morocco",
    "MAS": "Malaysia", "MEX": "Mexico", "MKD": "North Macedonia", "MLI": "Mali",
    "MNE": "Montenegro", "MOZ": "Mozambique", "MTN": "Mauritania", "MTQ": "Martinique",
    "NED": "Netherlands", "NGA": "Nigeria", "NIG": "Niger", "NIR": "Northern Ireland",
    "NOR": "Norway", "NZL": "New Zealand", "PAN": "Panama", "PAR": "Paraguay",
    "PER": "Peru", "POL": "Poland", "POR": "Portugal", "ROU": "Romania",
    "RSA": "South Africa", "RUS": "Russia", "SCO": "Scotland", "SEN": "Senegal",
    "SLE": "Sierra Leone", "SRB": "Serbia", "SUI": "Switzerland", "SUR": "Suriname",
    "SVK": "Slovakia", "SVN": "Slovenia", "SWE": "Sweden", "TAN": "Tanzania",
    "THA": "Thailand", "TOG": "Togo", "TRI": "Trinidad & Tobago", "TUN": "Tunisia",
    "TUR": "Turkey", "UKR": "Ukraine", "URU": "Uruguay", "USA": "United States",
    "UZB": "Uzbekistan", "VEN": "Venezuela", "WAL": "Wales", "ZAM": "Zambia",
    "ZIM": "Zimbabwe",
}

st.set_page_config(page_title="Big 5 Stats 2025-26", page_icon="⚽", layout="wide")

# ── Data ──────────────────────────────────────────────────────────────────────

@st.cache_data
def load_data():
    df = pd.read_csv("pl_players.csv")
    df["nation"] = df["nation"].map(NATION_NAMES).fillna(df["nation"])
    df["pos_primary"] = df["pos"].str.split(",").str[0]
    numeric = ["MP", "Min", "90s", "Gls", "Ast", "G+A", "Sh", "SoT",
               "SoT%", "xG", "xA", "npxG", "KP", "CrdY", "CrdR", "Fls", "Fld"]
    df[numeric] = df[numeric].apply(pd.to_numeric, errors="coerce")
    return df


df = load_data()

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## Big 5 Stats 2025-26")
    st.caption("FBref · Understat")
    st.divider()

    all_leagues = sorted(df["league"].dropna().unique())
    leagues = st.multiselect("League", all_leagues, default=all_leagues)

    all_teams = sorted(df.loc[df["league"].isin(leagues), "team"].dropna().unique())
    teams = st.multiselect("Club", all_teams, default=all_teams)

    positions = st.multiselect("Position", ["FW", "MF", "DF", "GK"],
                               default=["FW", "MF", "DF", "GK"])

    all_nations = sorted(df["nation"].dropna().unique())
    nations = st.multiselect("Nationality", all_nations, default=all_nations)

    min_min = st.slider("Min minutes played", 0, int(df["Min"].max()), 270, 90)

fdf = df[
    df["league"].isin(leagues) &
    df["team"].isin(teams) &
    df["pos_primary"].isin(positions) &
    df["nation"].isin(nations) &
    (df["Min"] >= min_min)
].copy()

# ── Per-90 toggle ─────────────────────────────────────────────────────────────

mode = st.radio("Stats mode", ["Total", "Per 90"], horizontal=True, label_visibility="collapsed")
per90 = mode == "Per 90"

st.divider()

# ── Build display table ───────────────────────────────────────────────────────

rate_cols = ["Gls", "Ast", "G+A", "xG", "xA", "npxG", "KP", "Sh", "SoT", "Fls", "Fld"]

tdf = fdf[["player", "nation", "team", "league", "pos", "Min", "90s", "MP",
           "Gls", "Ast", "G+A", "xG", "xA", "npxG", "KP",
           "Sh", "SoT", "SoT%", "CrdY", "CrdR", "Fls", "Fld"]].copy()

if per90:
    for col in rate_cols:
        tdf[col] = (tdf[col] / tdf["90s"]).round(2)
    tdf = tdf.drop(columns=["Min", "MP"])
    tdf = tdf.rename(columns={"90s": "90s played"})
    col_order = ["player", "nation", "team", "league", "pos", "90s played",
                 "Gls", "Ast", "G+A", "xG", "xA", "npxG", "KP",
                 "Sh", "SoT", "SoT%", "CrdY", "CrdR", "Fls", "Fld"]
else:
    tdf[rate_cols] = tdf[rate_cols].round(1)
    col_order = ["player", "nation", "team", "league", "pos", "Min", "MP",
                 "Gls", "Ast", "G+A", "xG", "xA", "npxG", "KP",
                 "Sh", "SoT", "SoT%", "CrdY", "CrdR", "Fls", "Fld"]

tdf = tdf[col_order].sort_values("xG", ascending=False, na_position="last").reset_index(drop=True)

# ── KPI strip ─────────────────────────────────────────────────────────────────

c1, c2, c3, c4, c5 = st.columns(5)
top_g  = fdf.loc[fdf["Gls"].idxmax()]
top_a  = fdf.loc[fdf["Ast"].idxmax()]
top_xg = fdf.dropna(subset=["xG"]).loc[fdf.dropna(subset=["xG"])["xG"].idxmax()]
top_kp = fdf.dropna(subset=["KP"]).loc[fdf.dropna(subset=["KP"])["KP"].idxmax()]

c1.metric("Players shown", len(fdf))
c2.metric("Top scorer",      f"{top_g['player']} ({int(top_g['Gls'])})")
c3.metric("Top assister",    f"{top_a['player']} ({int(top_a['Ast'])})")
c4.metric("Top xG",          f"{top_xg['player']} ({top_xg['xG']:.1f})")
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
        "nation":     st.column_config.TextColumn("Nation", width="small"),
        "team":       st.column_config.TextColumn("Club"),
        "league":     st.column_config.TextColumn("League"),
        "pos":        st.column_config.TextColumn("Pos",   width="small"),
        "Min":        st.column_config.NumberColumn("Min",  format="%d"),
        "90s played": st.column_config.NumberColumn("90s",  format="%.1f"),
        "MP":         st.column_config.NumberColumn("MP",   format="%d"),
        "Gls":        st.column_config.NumberColumn("Gls",  format="%.1f" if per90 else "%d"),
        "Ast":        st.column_config.NumberColumn("Ast",  format="%.1f" if per90 else "%d"),
        "G+A":        st.column_config.NumberColumn("G+A",  format="%.1f" if per90 else "%d"),
        "xG":         st.column_config.NumberColumn("xG",   format="%.2f"),
        "xA":         st.column_config.NumberColumn("xA",   format="%.2f"),
        "npxG":       st.column_config.NumberColumn("npxG", format="%.2f"),
        "KP":         st.column_config.NumberColumn("Key Passes", format="%.1f" if per90 else "%d"),
        "Sh":         st.column_config.NumberColumn("Shots",format="%.1f" if per90 else "%d"),
        "SoT":        st.column_config.NumberColumn("SoT",  format="%.1f" if per90 else "%d"),
        "SoT%":       st.column_config.NumberColumn("SoT%", format="%.1f"),
        "CrdY":       st.column_config.NumberColumn("YC",          format="%.1f" if per90 else "%d"),
        "CrdR":       st.column_config.NumberColumn("RC",          format="%.1f" if per90 else "%d"),
        "Fls":        st.column_config.NumberColumn("Fouls",       format="%.1f" if per90 else "%d"),
        "Fld":        st.column_config.NumberColumn("Times Fouled", format="%.1f" if per90 else "%d"),
    },
)
