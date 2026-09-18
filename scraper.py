"""
Fetches 2025-26 Big-5 European league player stats from two sources:

  FBref  (via soccerdata) — minutes, goals, assists, shots on target, cards
  Understat              — xG, xA, key passes, npxG

Results are merged and saved to pl_players.csv.
Run once; both sources cache locally so subsequent runs are instant.

    pip install soccerdata
"""
import unicodedata
import warnings

import pandas as pd
import soccerdata as sd

warnings.filterwarnings("ignore")

LEAGUES = [
    "ENG-Premier League",
    "ESP-La Liga",
    "GER-Bundesliga",
    "ITA-Serie A",
    "FRA-Ligue 1",
]
SEASON = "2025-2026"


def normalize(s: str) -> str:
    """Lowercase, strip accents — used for fuzzy player-name matching."""
    return (
        unicodedata.normalize("NFKD", str(s))
        .encode("ascii", "ignore")
        .decode()
        .lower()
        .strip()
    )


def fetch_fbref(leagues: list[str], season: str) -> pd.DataFrame:
    fbref = sd.FBref(leagues=leagues, seasons=season)

    print("Fetching FBref standard stats...")
    std = fbref.read_player_season_stats("standard").reset_index()
    std.columns = [
        "_".join(str(p) for p in col).strip("_") if isinstance(col, tuple) else col
        for col in std.columns
    ]
    std = std.rename(columns={
        "Playing Time_MP":  "MP",
        "Playing Time_Min": "Min",
        "Playing Time_90s": "90s",
        "Performance_Gls":  "Gls",
        "Performance_Ast":  "Ast",
        "Performance_G+A":  "G+A",
        "Performance_CrdY": "CrdY",
        "Performance_CrdR": "CrdR",
    })

    print("Fetching FBref shooting stats...")
    sht = fbref.read_player_season_stats("shooting").reset_index()
    sht.columns = [
        "_".join(str(p) for p in col).strip("_") if isinstance(col, tuple) else col
        for col in sht.columns
    ]
    sht = sht.rename(columns={
        "Standard_Sh":   "Sh",
        "Standard_SoT":  "SoT",
        "Standard_SoT%": "SoT%",
    })

    print("Fetching FBref misc stats...")
    msc = fbref.read_player_season_stats("misc").reset_index()
    msc.columns = [
        "_".join(str(p) for p in col).strip("_") if isinstance(col, tuple) else col
        for col in msc.columns
    ]
    msc = msc.rename(columns={
        "Performance_Fls": "Fls",
        "Performance_Fld": "Fld",
    })

    key = ["league", "player", "team"]
    return (
        std[key + ["nation", "pos", "MP", "Min", "90s", "Gls", "Ast", "G+A", "CrdY", "CrdR"]]
        .merge(sht[key + ["Sh", "SoT", "SoT%"]], on=key, how="left")
        .merge(msc[key + ["Fls", "Fld"]], on=key, how="left")
    )


def fetch_understat(leagues: list[str], season: str) -> pd.DataFrame:
    print("Fetching Understat stats (xG, xA, key passes)...")
    frames = []
    for lg in leagues:
        u = sd.Understat(leagues=lg, seasons=season)
        df = u.read_player_season_stats().reset_index()
        frames.append(df)
    udf = pd.concat(frames, ignore_index=True)

    udf = udf.rename(columns={
        "xg":         "xG",
        "xa":         "xA",
        "np_xg":      "npxG",
        "key_passes":  "KP",
    })
    udf["_norm_player"] = udf["player"].map(normalize)
    udf["_norm_team"]   = udf["team"].map(normalize)
    return udf[["league", "_norm_player", "_norm_team", "xG", "xA", "npxG", "KP"]]


def merge_sources(fbref_df: pd.DataFrame, understat_df: pd.DataFrame) -> pd.DataFrame:
    fbref_df["_norm_player"] = fbref_df["player"].map(normalize)
    fbref_df["_norm_team"]   = fbref_df["team"].map(normalize)

    # 1. Exact match on league + normalised player + normalised team
    merged = fbref_df.merge(
        understat_df,
        on=["league", "_norm_player", "_norm_team"],
        how="left",
    )

    # 2. For rows still missing xG, try matching on league + player only
    #    (handles team-name mismatches like "Man City" vs "Manchester City")
    missing = merged["xG"].isna()
    if missing.any():
        player_only = understat_df.drop_duplicates(["league", "_norm_player"])
        patch = fbref_df[missing][["league", "_norm_player"]].merge(
            player_only[["league", "_norm_player", "xG", "xA", "npxG", "KP"]],
            on=["league", "_norm_player"],
            how="left",
        )
        for col in ["xG", "xA", "npxG", "KP"]:
            merged.loc[missing, col] = patch[col].values

    merged = merged.drop(columns=["_norm_player", "_norm_team"])

    # Friendly league labels
    label_map = {
        "ENG-Premier League": "Premier League",
        "ESP-La Liga":        "La Liga",
        "GER-Bundesliga":     "Bundesliga",
        "ITA-Serie A":        "Serie A",
        "FRA-Ligue 1":        "Ligue 1",
    }
    merged["league"] = merged["league"].replace(label_map)
    return merged


def main():
    fbref_df     = fetch_fbref(LEAGUES, SEASON)
    understat_df = fetch_understat(LEAGUES, SEASON)
    df           = merge_sources(fbref_df, understat_df)

    numeric = ["MP", "Min", "90s", "Gls", "Ast", "G+A", "CrdY", "CrdR",
               "Sh", "SoT", "SoT%", "xG", "xA", "npxG", "KP", "Fls", "Fld"]
    df[numeric] = df[numeric].apply(pd.to_numeric, errors="coerce")

    df.to_csv("pl_players.csv", index=False)
    print(f"\nSaved pl_players.csv — {len(df)} players across {df['league'].nunique()} leagues")
    print(df.groupby("league")[["player"]].count().rename(columns={"player": "players"}).to_string())


if __name__ == "__main__":
    main()
