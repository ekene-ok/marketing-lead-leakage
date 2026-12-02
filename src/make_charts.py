"""Charts for the README, from results/. Run with CHART_THEME=dark as well for the dark-mode versions."""
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand_style as b

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "charts"
HL = b.PROJECT["marketing-lead-leakage"]
SRC = "made-up Ashgrove Research leads, 24,000 marketing leads, October 2025 to September 2026"


def money(v):
    sign = "-" if v < 0 else ""
    v = abs(v)
    return f"{sign}${v / 1e6:.1f}M" if v >= 1e6 else f"{sign}${v / 1e3:.0f}K"


def main():
    OUT.mkdir(exist_ok=True)
    h = pd.read_csv(RES / "headline_numbers.csv", index_col=0)["value"]
    team = pd.read_csv(RES / "by_team.csv").set_index("team")

    # 1. Where the money in never-worked leads sits (adjusted for reps skipping weaker leads)
    v = pd.read_csv(RES / "value_adjusted_by_team.csv")
    unrouted = pd.read_csv(RES / "value_of_unworked.csv").set_index("team").never_routed
    share_top2 = v.value_likely_adjusted.head(2).sum() / v.value_likely_adjusted.sum()
    fig, ax = b.chart(height=5.8, label_in=1.9)
    b.titles(fig, f"Two teams hold {share_top2:.0%} of the {money(v.value_likely_adjusted.sum())} in leads nobody worked",
             "Likely first-year value of marketing leads never worked, by team, adjusted for reps skipping weaker leads")
    b.hbar(ax, list(v.team), list(v.value_likely_adjusted), {0, 1}, money, HL, room=0.4,
           sublabels=[f"{team.loc[t, 'share_never_worked']:.0%} of leads never worked" for t in v.team])
    top = v.iloc[0]
    b.note_after(ax, money(top.value_likely_adjusted), f"{unrouted[top.team]:,.0f} never reached a rep")
    b.credit(fig, SRC)
    b.save(fig, OUT / "01_value_of_unworked_by_team.png")

    # 2. Speed to lead
    s = pd.read_csv(RES / "conversion_by_speed.csv")
    labels = [x.split(". ")[1] for x in s.speed]
    fig, ax = b.chart(height=4.2, label_in=0.0, xaxis="ticks", right_in=0.3)
    ratio = s.opportunity_rate.iloc[0] / s.opportunity_rate.iloc[-1]
    b.titles(fig, f"Leads worked within an hour convert {ratio:.1f} times as often as those left 3+ days",
             "Share of worked marketing leads that became a sales opportunity, by time to first touch")
    b.vbar(ax, labels, list(s.opportunity_rate), {0}, lambda x: f"{x:.0%}", HL, ymax=0.25)
    b.note(ax, 0.42, 0.229, f"only {s.leads.iloc[0] / s.leads.sum():.0%} of worked leads", va="center")
    b.credit(fig, SRC)
    b.save(fig, OUT / "02_conversion_by_speed.png")

    # 3. Which kinds of lead are skipped most
    t = pd.read_csv(RES / "value_by_lead_type.csv").sort_values("share_never_worked", ascending=False)
    fig, ax = b.chart(height=6.4, label_in=2.5)
    b.titles(fig, f"Reps skip {float(h['analyst_requests_never_worked']):.0%} of members who asked to speak to an analyst",
             "Share of each kind of marketing lead that was never worked")
    b.hbar(ax, list(t.lead_type), list(t.share_never_worked),
           {list(t.lead_type).index("Member asked for an analyst")}, lambda x: f"{x:.0%}", HL,
           sublabels=[f"{bz}, {n:,} leads" for bz, n in zip(t.business, t.leads)], room=0.45)
    b.note_after(ax, f"{float(h['analyst_requests_never_worked']):.0%}", "the Customer lead most likely to buy")
    b.credit(fig, SRC)
    b.save(fig, OUT / "03_never_worked_by_lead_type.png")

    # 4. Three ways to work more leads
    pl = pd.read_csv(RES / "capacity_plans.csv")
    order = [2, 0, 1]
    labels = ["Re-rank leads, same reps", "Add about three reps", "Make today's reps work every lead"]
    fig, ax = b.chart(height=3.9, label_in=2.6)
    b.titles(fig, "Three more reps beat re-ranking; stretching today's team risks a loss",
             "Net first-year value a year, likely case with low to high range")
    b.dotrange(ax, labels, [pl.net_value_likely[i] / 1e6 for i in order], [pl.net_value_low[i] / 1e6 for i in order],
               [pl.net_value_high[i] / 1e6 for i in order], {0, 1}, lambda x: money(x * 1e6), HL,
               xlim=(-1.2, 7.4), zero=True,
               sublabels=["free, starts this month", f"cost about {money(float(h['added_cost_likely']))} a year",
                          "every first reply slows down"])
    b.credit(fig, "Made-up Ashgrove Research leads; capacity assumptions in src/run_analysis.py")
    b.save(fig, OUT / "04_capacity_plans.png")

    # 5. Why the first estimate ran high: skipped leads look weaker
    fig, ax = b.chart(height=3.4, label_in=2.4)
    b.titles(fig, "Reps skip the leads that look weaker, so the first estimate ran high",
             "Share of leads with each sign, untouched against worked")
    b.paired_hbar(ax, ["Senior contact", "Personal email"],
                  [float(h["worked_share_senior"]) * 100, float(h["worked_share_personal"]) * 100],
                  [float(h["skipped_share_senior"]) * 100, float(h["skipped_share_personal"]) * 100],
                  {0, 1}, lambda x: f"{x:.0f}%", HL, names=("Worked", "Never worked"))
    b.credit(fig, SRC)
    b.save(fig, OUT / "05_skipped_leads_look_weaker.png")


if __name__ == "__main__":
    main()
