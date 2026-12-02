"""One-page monthly lead review for each sales director, for the latest month in the data.

Each page compares the team's month with its own 12-month average and with the company,
puts a dollar figure on the leads nobody worked, and picks up to three next steps from simple rules.
Writes reviews/<team>.md and reviews/README.md. Run after src/run_analysis.py.
"""
from pathlib import Path
import sys
import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_analysis import lead_values, UNSEEN_GAP

ROOT = Path(__file__).resolve().parents[1]
DATA, RES, OUT = ROOT / "data", ROOT / "results", ROOT / "reviews"
HIGH_INTENT = {"Demo request", "Member asked for an analyst", "Free research trial"}


def unit_values(con):
    """First-order value of one never-worked lead of each type (kept for comparison; the pages use lead_values)."""
    return con.execute("""
        WITH rates AS (SELECT lead_type, business, AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END) AS opp
                       FROM leads WHERE hours_to_first_touch IS NOT NULL GROUP BY lead_type, business),
             money AS (SELECT business,
                              AVG(CASE WHEN won THEN 1.0 ELSE 0 END) FILTER (WHERE opportunity) AS win,
                              AVG(won_value) FILTER (WHERE won) AS avg_value
                       FROM leads GROUP BY business)
        SELECT lead_type, opp * win * avg_value AS unit_value FROM rates JOIN money USING (business)
    """).df().set_index("lead_type")["unit_value"]


def stats(d):
    worked = d.hours_to_first_touch.notna()
    disq = d.disposition == "Disqualified"
    return {
        "leads": len(d),
        "never_worked": (~worked).mean(),
        "unrouted": (~d.routed).mean(),
        "within_a_day": (d.hours_to_first_touch <= 24).mean(),
        "median_hours": d.hours_to_first_touch.median(),
        "no_reason": (disq & d.disqualify_reason.isna()).sum() / max(disq.sum(), 1),
        "value_never_worked": d.loc[~worked, "unit_value"].sum(),
        "high_intent_never_worked": int((~worked & d.lead_type.isin(HIGH_INTENT)).sum()),
    }


def steps(m, company):
    """Up to three next steps, most valuable first."""
    out = []
    if m["unrouted"] > 0.05:
        out.append(f"**Fix routing.** {m['unrouted']:.0%} of this month's leads never reached a rep. Agree a catch-all "
                   "owner with Marketing Operations so no lead lands without one.")
    if m["high_intent_never_worked"] > 0:
        out.append(f"**Work the {m['high_intent_never_worked']} high-intent leads still untouched** (demo requests, "
                   "trial sign-ups and members asking for an analyst) this week, before anything else.")
    if m["within_a_day"] < 0.6:
        out.append(f"**Set a one-day follow-up target.** Only {m['within_a_day']:.0%} of leads were worked within a day "
                   f"(company: {company['within_a_day']:.0%}). Review the never-worked list in each weekly team meeting.")
    if m["no_reason"] > 0.3:
        out.append(f"**Require a reason to disqualify.** {m['no_reason']:.0%} of disqualified leads had none, "
                   "so Marketing can't learn which campaigns bring poor leads.")
    if not out:
        out.append("**Keep the rhythm.** Follow-up is ahead of the company; share what this team does at the next "
                   "sales leadership meeting.")
    return out[:3]


def pct(v):
    return f"{v:.0%}"


def main():
    con = duckdb.connect()
    con.execute(f"CREATE TABLE leads AS SELECT * FROM read_csv_auto('{DATA / 'leads.csv'}')")
    leads = con.execute("SELECT * FROM leads").df()
    # value of each lead if worked at its team's usual speed, matched on what reps can see, with the likely
    # allowance for what they can't (see run_analysis.second_order)
    leads["unit_value"] = lead_values(leads)[0]["ev_usual_speed"].to_numpy() * UNSEEN_GAP[1]
    leads["month"] = pd.to_datetime(leads.created_at).dt.to_period("M")
    month = leads.month.max()
    label = month.strftime("%B %Y")
    OUT.mkdir(exist_ok=True)
    company = stats(leads[leads.month == month])
    index = []
    for team, d in leads.groupby("team"):
        m, year = stats(d[d.month == month]), stats(d)
        rows = [
            ("Marketing leads", f"{m['leads']:,}", f"{year['leads'] / 12:,.0f} a month", f"{company['leads'] / 7:,.0f} a team"),
            ("Never worked", pct(m["never_worked"]), pct(year["never_worked"]), pct(company["never_worked"])),
            ("Never reached a rep", pct(m["unrouted"]), pct(year["unrouted"]), pct(company["unrouted"])),
            ("Worked within a day", pct(m["within_a_day"]), pct(year["within_a_day"]), pct(company["within_a_day"])),
            ("Typical hours to first touch", f"{m['median_hours']:.0f}", f"{year['median_hours']:.0f}", f"{company['median_hours']:.0f}"),
            ("Disqualified with no reason", pct(m["no_reason"]), pct(year["no_reason"]), pct(company["no_reason"])),
        ]
        table = "\n".join(["| Measure | This month | Team, 12-month average | Company, this month |",
                           "|---|---|---|---|"] + [f"| {a} | {b_} | {c} | {e} |" for a, b_, c, e in rows])
        slug = team.lower().replace(" ", "-")
        page = f"""# {team}: marketing lead review, {label}

For the monthly 30-minute review with the {team} director. Made-up data for Ashgrove Research, a fictional company.

## The headline

{m['never_worked']:.0%} of this month's {m['leads']:,} marketing leads were never worked. Based on how similar-looking leads convert when someone follows up, at this team's usual speed and allowing for reps skipping the weaker ones, they were worth about **${m['value_never_worked'] / 1e3:,.0f}K** in first-year memberships.

## The numbers

{table}

## Next steps

""" + "\n".join(f"{i}. {s}" for i, s in enumerate(steps(m, company), 1)) + """

## Bring back to Marketing

- Which campaigns brought leads the team chose not to work, and why
- Any lead type the team wants more of, or less of, next quarter
"""
        (OUT / f"{slug}.md").write_text(page)
        index.append((team, slug, m))
    lines = [f"# Monthly lead reviews, {label}", "",
             "One page per sales director, rebuilt each month by `src/make_reviews.py`. How the review runs is in "
             "[docs/review_rhythm.md](../docs/review_rhythm.md).", "",
             "| Team | Never worked | Worked within a day | Value of never-worked leads |", "|---|---|---|---|"]
    for team, slug, m in sorted(index, key=lambda x: -x[2]["value_never_worked"]):
        lines.append(f"| [{team}]({slug}.md) | {pct(m['never_worked'])} | {pct(m['within_a_day'])} | "
                     f"${m['value_never_worked'] / 1e3:,.0f}K |")
    (OUT / "README.md").write_text("\n".join(lines) + "\n")
    print(f"{len(index)} reviews for {label}")


if __name__ == "__main__":
    main()
