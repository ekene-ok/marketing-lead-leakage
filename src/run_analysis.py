"""Runs every query in sql/ against the leads and writes results/ plus the headline numbers.

Run: python src/run_analysis.py   (makes the data first if it is missing)
"""
from pathlib import Path
import sys
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, SQL, RES = ROOT / "data", ROOT / "sql", ROOT / "results"
sys.path.insert(0, str(ROOT / "src"))


def load():
    if not (DATA / "leads.csv").exists():
        import generate_data
        generate_data.main()
    con = duckdb.connect()
    con.execute(f"CREATE TABLE leads AS SELECT * FROM read_csv_auto('{DATA / 'leads.csv'}')")
    return con


def main():
    con = load()
    RES.mkdir(exist_ok=True)
    out = {}
    for f in sorted(SQL.glob("*.sql")):
        df = con.execute(f.read_text()).df()
        stem = f.stem.split("_", 1)[1]
        df.to_csv(RES / f"{stem}.csv", index=False)
        out[stem] = df

    funnel = out["leakage_funnel"].set_index("business")
    val = out["value_of_unworked"]
    speed = out["conversion_by_speed"].set_index("speed")
    team = out["by_team"].set_index("team")
    types = out["value_by_lead_type"].set_index("lead_type")
    leads = con.execute("SELECT * FROM leads").df()

    h = {
        "leads": int(funnel.loc["All", "created"]),
        "share_never_worked": round(1 - funnel.loc["All", "worked"] / funnel.loc["All", "created"], 3),
        "never_worked": int(funnel.loc["All", "created"] - funnel.loc["All", "worked"]),
        "share_unrouted": round(1 - funnel.loc["All", "routed_to_owner"] / funnel.loc["All", "created"], 3),
        "share_of_unrouted_never_worked": round(leads.loc[~leads.routed, "hours_to_first_touch"].isna().mean(), 3),
        "won_value_from_worked_leads": int(leads.won_value.sum()),
        "value_unworked_low": int(val.value_low.sum()),
        "value_unworked_likely": int(val.value_likely.sum()),
        "value_unworked_high": int(val.value_high.sum()),
        "opp_rate_within_1h": float(speed.loc["1. Within 1 hour", "opportunity_rate"]),
        "opp_rate_over_3_days": float(speed.loc["5. Over 3 days", "opportunity_rate"]),
        "top_team": val.iloc[0].team,
        "top_team_value_likely": int(val.iloc[0].value_likely),
        "top_two_teams_share_of_value": round(val.value_likely.head(2).sum() / val.value_likely.sum(), 3),
        "customer_share_never_worked": round(1 - funnel.loc["Customer", "worked"] / funnel.loc["Customer", "created"], 3),
        "acquisition_share_never_worked": round(1 - funnel.loc["Acquisition", "worked"] / funnel.loc["Acquisition", "created"], 3),
        "analyst_requests_never_worked": float(types.loc["Member asked for an analyst", "share_never_worked"]),
        "best_team_never_worked": float(team.share_never_worked.min()),
        "worst_team_never_worked": float(team.share_never_worked.max()),
        "disqualified_no_reason": round(
            ((leads.disposition == "Disqualified") & leads.disqualify_reason.isna()).sum()
            / (leads.disposition == "Disqualified").sum(), 3),
    }
    pd.Series(h).to_csv(RES / "headline_numbers.csv", header=["value"])
    for k, v in h.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
