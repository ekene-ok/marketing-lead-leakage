"""Made-up marketing leads for Ashgrove Research, a fictional membership research firm.

Ashgrove sells yearly research memberships to IT and HR leaders. Its Acquisition business wins new members;
its Customer business grows existing ones. Marketing hands both businesses leads, and seven sales teams work them.

The problems to be found are planted at known rates:
- some teams leave far more leads untouched than others
- leads that are never routed to an owner are almost never worked
- the faster a lead is worked, the more often it turns into a sales opportunity
- Customer account teams skip member leads more often, although those leads convert well
- many leads are closed as "disqualified" with no reason given
- reps skip the leads that look weakest: each lead has a hidden quality, reps see part of it (seniority of the
  contact, work or personal email) and skip low-quality leads more often. So untouched leads would convert below
  worked leads of the same type, and a "same as similar worked leads" estimate runs high

Writes data/leads.csv, and data/_truth.csv with what each untouched lead would really have been worth if worked
at its team's usual speed (only the tests read it). Run: python src/generate_data.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 2026
N = 24_000
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "leads.csv"

# team: business, share of leads, chance a lead is never routed, chance a routed lead is never worked,
#       typical hours to first touch for worked leads, chance a disqualified lead gets no reason
TEAMS = {
    "Acquisition East":        ("Acquisition", 0.19, 0.03, 0.12, 5,  0.15),
    "Acquisition Central":     ("Acquisition", 0.17, 0.04, 0.18, 9,  0.20),
    "Acquisition West":        ("Acquisition", 0.15, 0.12, 0.30, 20, 0.45),
    "Acquisition US":          ("Acquisition", 0.18, 0.05, 0.22, 12, 0.25),
    "Customer Enterprise":     ("Customer",    0.12, 0.04, 0.34, 26, 0.40),
    "Customer Mid-market":     ("Customer",    0.11, 0.08, 0.40, 30, 0.50),
    "Customer Public Sector":  ("Customer",    0.08, 0.03, 0.15, 8,  0.20),
}
# lead type: business, share within the business, chance of an opportunity if worked within an hour,
#            how much more often reps skip it (1 = average)
TYPES = {
    "Demo request":            ("Acquisition", 0.14, 0.46, 0.5),
    "Free research trial":     ("Acquisition", 0.20, 0.27, 0.8),
    "Webinar attendee":        ("Acquisition", 0.30, 0.12, 1.2),
    "Content download":        ("Acquisition", 0.26, 0.07, 1.5),
    "Event visitor":           ("Acquisition", 0.10, 0.15, 1.0),
    "Member asked for an analyst": ("Customer", 0.22, 0.42, 0.7),
    "Usage points to expansion":   ("Customer", 0.28, 0.24, 1.1),
    "Member webinar":              ("Customer", 0.30, 0.11, 1.2),
    "Member event":                ("Customer", 0.20, 0.13, 1.0),
}
WIN = {"Acquisition": 0.26, "Customer": 0.41}                 # chance an opportunity is won
VALUE = {"Acquisition": 36_000, "Customer": 17_000}           # typical first-year membership value
REPS_PER_TEAM = 6
SKIP_ON_QUALITY = 0.6      # how strongly a lead's hidden quality lowers its chance of being skipped
CONVERT_ON_QUALITY = 0.4   # how strongly hidden quality raises its chance of becoming an opportunity


def speed_factor(hours):
    """Share of the best-case opportunity rate kept, by hours to first touch."""
    return np.select([hours <= 1, hours <= 4, hours <= 24, hours <= 72], [1.0, 0.86, 0.70, 0.50], 0.34)


def main():
    rng = np.random.default_rng(SEED)
    teams = list(TEAMS)
    team = rng.choice(teams, size=N, p=[TEAMS[t][1] for t in teams])
    business = np.array([TEAMS[t][0] for t in team])
    lead_type = np.empty(N, dtype=object)
    for biz in ("Acquisition", "Customer"):
        names = [k for k, v in TYPES.items() if v[0] == biz]
        p = np.array([TYPES[k][1] for k in names])
        idx = np.where(business == biz)[0]
        lead_type[idx] = rng.choice(names, size=len(idx), p=p / p.sum())

    created = pd.Timestamp("2025-10-01") + pd.to_timedelta(rng.uniform(0, 365, N), unit="D")
    # hidden lead quality, and the two signals of it a rep can see
    quality = rng.normal(0, 1, N)
    seniority = np.select([quality + rng.normal(0, 1, N) > 0.8, quality + rng.normal(0, 1, N) < -0.8],
                          ["Senior", "Junior"], "Manager")
    email_type = np.where(quality + rng.normal(0, 1, N) < -1.0, "Personal", "Work")

    unrouted_p = np.array([TEAMS[t][2] for t in team])
    routed = rng.random(N) >= unrouted_p
    skip_p = (np.array([TEAMS[t][3] for t in team]) * np.array([TYPES[k][3] for k in lead_type])
              * np.exp(-SKIP_ON_QUALITY * quality) / np.exp(SKIP_ON_QUALITY ** 2 / 2))
    worked = routed & (rng.random(N) >= np.clip(skip_p, 0, 0.95))
    worked |= (~routed) & (rng.random(N) < 0.05)               # a few unrouted leads get picked up anyway
    typical = np.array([TEAMS[t][4] for t in team])
    hours = np.where(worked, np.round(rng.lognormal(np.log(typical), 1.1), 1), np.nan)
    hours = np.where(worked, np.clip(hours, 0.1, 30 * 24), np.nan)

    lift = np.exp(CONVERT_ON_QUALITY * quality) / np.exp(CONVERT_ON_QUALITY ** 2 / 2)
    base = np.clip(np.array([TYPES[k][2] for k in lead_type]) * lift, 0, 0.95)
    p_opp = np.where(worked, base * speed_factor(np.nan_to_num(hours, nan=999)), 0.0)
    opp = rng.random(N) < p_opp
    won = opp & (rng.random(N) < np.array([WIN[b] for b in business]))
    value = np.where(won, np.round(rng.lognormal(np.log([VALUE[b] for b in business]), 0.35), -2), 0)

    noreason_p = np.array([TEAMS[t][5] for t in team])
    disq = worked & ~opp & (rng.random(N) < 0.55)
    disposition = np.select([opp, disq, worked], ["Opportunity", "Disqualified", "Nurture"], "Never worked")
    reason = np.where(disposition == "Disqualified",
                      np.where(rng.random(N) < noreason_p, "",
                               rng.choice(["No budget", "Wrong contact", "Already a member", "Not a fit", "No response"], N)),
                      "")
    rep = np.where(routed, [f"{t.split()[0][:3]}-{t.split()[-1][:3]}-{rng.integers(1, REPS_PER_TEAM + 1)}" for t in team], "")

    df = pd.DataFrame({
        "lead_id": [f"L{i:06d}" for i in range(1, N + 1)], "created_at": created.round("min"), "business": business,
        "team": team, "owner": rep, "lead_type": lead_type, "contact_level": seniority, "email_type": email_type,
        "routed": routed, "hours_to_first_touch": hours,
        "disposition": disposition, "disqualify_reason": reason, "opportunity": opp, "won": won, "won_value": value,
    }).sort_values("created_at")
    OUT.parent.mkdir(exist_ok=True)
    df.to_csv(OUT, index=False)

    # Planted truth: value of each untouched lead if worked at its team's usual speed (expected, not drawn)
    typical_speed = speed_factor(np.array([TEAMS[t][4] for t in team], dtype=float))
    value_if_worked = base * typical_speed * np.array([WIN[b] for b in business]) * np.array([VALUE[b] for b in business])
    truth = pd.DataFrame({"lead_id": [f"L{i:06d}" for i in range(1, N + 1)], "worked": worked,
                          "value_if_worked_at_usual_speed": np.round(value_if_worked, 2)})
    truth[~truth.worked].drop(columns="worked").to_csv(OUT.parent / "_truth.csv", index=False)
    print(f"{len(df):,} leads, {(~df.routed).mean():.1%} unrouted, {(df.disposition == 'Never worked').mean():.1%} never worked")


if __name__ == "__main__":
    main()
