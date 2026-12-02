"""Runs every query in sql/ against the leads and writes results/ plus the headline numbers.

Beyond the first-order estimate, it works out three second-order effects:
  1. Selection: reps skip leads that look weaker, so untouched leads convert below worked leads of the same type.
     Matching on what reps can see (type, seniority, email type) and on each team's usual speed removes part of
     the gap; the rest is a stated range (UNSEEN_GAP) that only a test can pin down.
  2. Capacity: working more leads takes rep hours. Three plans are compared: add capacity, work everything with
     today's reps (everything slows down), and re-rank leads within today's capacity.
  3. What decides it: a one-at-a-time swing, and the size of a test that measures the unseen gap.

Run: python src/run_analysis.py   (makes the data first if it is missing)
"""
from pathlib import Path
import sys
import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, SQL, RES = ROOT / "data", ROOT / "sql", ROOT / "results"
sys.path.insert(0, str(ROOT / "src"))

# Assumptions: (low, likely, high)
UNSEEN_GAP = (0.70, 0.85, 1.00)       # untouched leads convert at this share of leads that look the same and were worked
HOURS_PER_LEAD = (0.5, 0.75, 1.0)     # rep hours to work one lead properly (calls, emails, notes)
COST_PER_HOUR = (45, 55, 65)          # loaded cost of a rep hour, dollars
SLOWDOWN = (1.4, 2.0, 3.0)            # how much longer first replies take if today's reps must work every lead
HOURS_PER_REP = 1_800
BANDS = [0, 1, 4, 24, 72, 1e9]
BAND_NAMES = ["Within 1 hour", "1 to 4 hours", "4 to 24 hours", "1 to 3 days", "Over 3 days"]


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
    h.update(second_order(leads))
    pd.Series(h).to_csv(RES / "headline_numbers.csv", header=["value"])
    for k, v in h.items():
        print(f"{k}: {v}")


def band(hours):
    return pd.cut(hours, BANDS, labels=BAND_NAMES)


def lead_values(leads, save=False):
    """Expected first-year value of every lead if worked at its team's usual speed, matched on what reps can see.
    Returns the leads with ev_usual_speed (and helper columns), the worked leads with speed bands, the speed
    effect by band and each team's usual hours to first touch."""
    worked = leads.hours_to_first_touch.notna()
    w = leads[worked].copy()
    # Speed: within each lead type, how a speed band converts against that type's average
    w["band"] = band(w.hours_to_first_touch)
    type_rate = w.groupby("lead_type").opportunity.mean()
    w["rel"] = w.opportunity / w.lead_type.map(type_rate)
    speed_rel = w.groupby("band", observed=False).rel.mean()
    if save:
        speed_rel.rename("conversion_against_type_average").to_csv(RES / "speed_effect.csv")
    team_hours = w.groupby("team").hours_to_first_touch.median()

    # Matched rate for every lead: same type, seniority and email type among worked leads (30+), else type
    cell = w.groupby(["lead_type", "contact_level", "email_type"]).opportunity.agg(["mean", "size"]).reset_index()
    L = leads.merge(cell, on=["lead_type", "contact_level", "email_type"], how="left")
    L["matched_rate"] = np.where(L["size"] >= 30, L["mean"], L.lead_type.map(type_rate))
    money = leads[leads.opportunity].groupby("business").won.mean() * leads[leads.won].groupby("business").won_value.mean()
    L["per_opp"] = L.business.map(money)
    # matched cells hold a mix of speeds; rescale each to its team's usual speed band
    cell_speed = w.assign(r=w.band.map(speed_rel).astype(float)).groupby(
        ["lead_type", "contact_level", "email_type"]).r.mean()
    L = L.merge(cell_speed.rename("cell_speed").reset_index(), on=["lead_type", "contact_level", "email_type"], how="left")
    L["cell_speed"] = L.cell_speed.fillna(1.0)
    L["team_speed"] = band(L.team.map(team_hours)).map(speed_rel).astype(float)
    L["ev_usual_speed"] = L.matched_rate / L.cell_speed * L.team_speed * L.per_opp
    return L, w, speed_rel, team_hours, type_rate


def second_order(leads):
    """Selection-adjusted value, capacity plans, a swing test and the size of a test of the unseen gap."""
    worked = leads.hours_to_first_touch.notna()
    L, w, speed_rel, team_hours, type_rate = lead_values(leads, save=True)
    un = L[~worked.to_numpy()]
    type_only = (un.lead_type.map(type_rate) * un.per_opp).sum()
    matched = (un.matched_rate * un.per_opp).sum()
    matched_speed = un.ev_usual_speed.sum()
    by_team = un.groupby("team").ev_usual_speed.sum() * UNSEEN_GAP[1]
    by_team.round().rename("value_likely_adjusted").sort_values(ascending=False).to_csv(RES / "value_adjusted_by_team.csv")
    value = [matched_speed * g for g in UNSEEN_GAP]

    # Capacity plans (likely values unless stated)
    n_un, n_w = int((~worked).sum()), int(worked.sum())
    def plan_add(gap=UNSEEN_GAP[1], hrs=HOURS_PER_LEAD[1], cost=COST_PER_HOUR[1]):
        return matched_speed * gap - n_un * hrs * cost
    def plan_stretch(slow=SLOWDOWN[1], gap=UNSEEN_GAP[1]):
        # every lead worked by today's reps: first replies take `slow` times longer
        new_w = band(w.hours_to_first_touch * slow).map(speed_rel).astype(float) / w.band.map(speed_rel).astype(float)
        lost_on_worked = (L.loc[worked.to_numpy(), "matched_rate"].to_numpy() * L.loc[worked.to_numpy(), "per_opp"].to_numpy()
                          * (1 - new_w.to_numpy())).sum()
        slow_team = band(un.team.map(team_hours) * slow).map(speed_rel).astype(float)
        gained = (un.ev_usual_speed / un.team_speed * slow_team).sum() * gap
        return gained - lost_on_worked
    def plan_rerank(gap=UNSEEN_GAP[1]):
        # within each team, work the leads with the highest expected value, same count as today
        Lr = L.assign(worked=worked.to_numpy(), ev=L.ev_usual_speed * np.where(worked.to_numpy(), 1.0, gap))
        Lr["route_value"] = L.ev_usual_speed                 # ranking uses what a rep can see
        gain = 0.0
        for team, g in Lr.groupby("team"):
            k = int(g.worked.sum())
            top = g.nlargest(k, "route_value")
            gain += top.ev.sum() - g.loc[g.worked, "ev"].sum()
        return gain
    plans = pd.DataFrame({
        "plan": ["Add about three reps and work every lead", "Work every lead with today's reps",
                 "Re-rank leads within today's capacity"],
        "net_value_likely": [plan_add(), plan_stretch(), plan_rerank()],
        "net_value_low": [plan_add(UNSEEN_GAP[0], HOURS_PER_LEAD[2], COST_PER_HOUR[2]),
                          plan_stretch(SLOWDOWN[2], UNSEEN_GAP[0]), plan_rerank(UNSEEN_GAP[0])],
        "net_value_high": [plan_add(UNSEEN_GAP[2], HOURS_PER_LEAD[0], COST_PER_HOUR[0]),
                           plan_stretch(SLOWDOWN[0], UNSEEN_GAP[2]), plan_rerank(UNSEEN_GAP[2])],
    })
    plans.round(-3).to_csv(RES / "capacity_plans.csv", index=False)
    reps_needed = n_un * HOURS_PER_LEAD[1] / HOURS_PER_REP

    # Swing test on the add-capacity plan
    sw = pd.DataFrame([
        {"assumption": "Untouched leads against similar worked ones", "at_low": plan_add(gap=UNSEEN_GAP[0]), "at_high": plan_add(gap=UNSEEN_GAP[2])},
        {"assumption": "Rep hours per lead", "at_low": plan_add(hrs=HOURS_PER_LEAD[2]), "at_high": plan_add(hrs=HOURS_PER_LEAD[0])},
        {"assumption": "Cost of a rep hour", "at_low": plan_add(cost=COST_PER_HOUR[2]), "at_high": plan_add(cost=COST_PER_HOUR[0])},
    ])
    sw["swing"] = sw.at_high - sw.at_low
    sw.sort_values("swing", ascending=False).round(-3).to_csv(RES / "sensitivity.csv", index=False)

    # Test of the unseen gap: route every lead still untouched after 3 days to one rep, and compare
    # their opportunity rate with the matched prediction. Leads needed to tell 0.70 from 1.00 (80% power).
    p_pred = float((un.matched_rate / un.cell_speed * speed_rel["Over 3 days"]).mean())
    d = p_pred * (UNSEEN_GAP[2] - UNSEEN_GAP[0])
    n_test = int(np.ceil((1.96 + 0.84) ** 2 * p_pred * (1 - p_pred) / d ** 2))
    per_month = n_un / 12

    truth_file = DATA / "_truth.csv"
    planted = pd.read_csv(truth_file).value_if_worked_at_usual_speed.sum() if truth_file.exists() else np.nan
    r = lambda x: int(round(x))
    return {
        "value_type_only": r(type_only), "value_matched": r(matched), "value_matched_speed": r(matched_speed),
        "value_adjusted_low": r(value[0]), "value_adjusted_likely": r(value[1]), "value_adjusted_high": r(value[2]),
        "overstatement_of_first_estimate": round(int(round(type_only)) / value[1] - 1, 3),
        "planted_value": r(planted),
        "plan_add_likely": r(plans.net_value_likely[0]), "plan_add_low": r(plans.net_value_low[0]),
        "plan_add_high": r(plans.net_value_high[0]),
        "plan_stretch_likely": r(plans.net_value_likely[1]), "plan_stretch_low": r(plans.net_value_low[1]),
        "plan_stretch_high": r(plans.net_value_high[1]),
        "plan_rerank_likely": r(plans.net_value_likely[2]), "plan_rerank_low": r(plans.net_value_low[2]),
        "plan_rerank_high": r(plans.net_value_high[2]),
        "added_cost_likely": r(n_un * HOURS_PER_LEAD[1] * COST_PER_HOUR[1]),
        "reps_needed": round(reps_needed, 1),
        "top_swing": sw.sort_values("swing", ascending=False).assumption.iloc[0],
        "test_leads_needed": n_test, "test_leads_per_month": r(per_month),
        "test_months": round(n_test / per_month, 1),
        "skipped_share_senior": round(float((leads.loc[~worked, "contact_level"] == "Senior").mean()), 3),
        "worked_share_senior": round(float((leads.loc[worked, "contact_level"] == "Senior").mean()), 3),
        "skipped_share_personal": round(float((leads.loc[~worked, "email_type"] == "Personal").mean()), 3),
        "worked_share_personal": round(float((leads.loc[worked, "email_type"] == "Personal").mean()), 3),
    }


if __name__ == "__main__":
    main()
