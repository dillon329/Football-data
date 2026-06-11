"""
Fetches 2025-26 Premier League player stats from two sources:

  FBref  (via soccerdata) — minutes, goals, assists, shots on target, cards
  Understat              — xG, xA, key passes, np_xG

Results are merged and saved to pl_players.csv.
Run once; both sources cache locally so subsequent runs are instant.

    pip install soccerdata
"""
import warnings
import pandas as pd
import soccerdata as sd

warnings.filterwarnings("ignore")

LEAGUE  = "ENG-Premier League"
SEASON  = "2025-2026"

# Understat uses slightly different names for 5 clubs
TEAM_MAP = {
    "Leeds":                    "Leeds United",
    "Manchester United":        "Manchester Utd",
    "Tottenham":                "Tottenham Hotspur",
    "West Ham":                 "West Ham United",
    "Wolverhampton Wanderers":  "Wolves",
}


def fetch_fbref():
    fbref = sd.FBref(leagues=LEAGUE, seasons=SEASON)

    print("Fetching FBref standard stats...")
    std = fbref.read_player_season_stats("standard").reset_index()
    std.columns = ["_".join(str(p) for p in col).strip("_") if isinstance(col, tuple) else col
                   for col in std.columns]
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
    sht.columns = ["_".join(str(p) for p in col).strip("_") if isinstance(col, tuple) else col
                   for col in sht.columns]
    sht = sht.rename(columns={
        "Standard_Sh":   "Sh",
        "Standard_SoT":  "SoT",
        "Standard_SoT%": "SoT%",
    })

    key = ["player", "team"]
    return std[key + ["pos", "MP", "Min", "90s", "Gls", "Ast", "G+A", "CrdY", "CrdR"]].merge(
        sht[key + ["Sh", "SoT", "SoT%"]], on=key, how="left"
    )


def fetch_understat():
    print("Fetching Understat stats (xG, xA, key passes)...")
    u = sd.Understat(leagues=LEAGUE, seasons=SEASON)
    df = u.read_player_season_stats().reset_index()
    df["team"] = df["team"].replace(TEAM_MAP)
    return df.rename(columns={
        "xg":        "xG",
        "xa":        "xA",
        "np_xg":     "npxG",
        "key_passes": "KP",
    })[["player", "team", "xG", "xA", "npxG", "KP"]]


def main():
    fbref_df     = fetch_fbref()
    understat_df = fetch_understat()

    df = fbref_df.merge(understat_df, on=["player", "team"], how="left")

    numeric = ["MP", "Min", "90s", "Gls", "Ast", "G+A", "CrdY", "CrdR",
               "Sh", "SoT", "SoT%", "xG", "xA", "npxG", "KP"]
    df[numeric] = df[numeric].apply(pd.to_numeric, errors="coerce")

    df.to_csv("pl_players.csv", index=False)
    print(f"\nSaved pl_players.csv — {len(df)} players, {df.shape[1]} columns")


if __name__ == "__main__":
    main()
