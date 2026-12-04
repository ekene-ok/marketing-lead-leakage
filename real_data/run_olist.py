"""Checks the leakage findings against real leads: Olist's public Marketing Funnel dataset.

Download the two files from https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist into real_data/raw/:
olist_marketing_qualified_leads_dataset.csv and olist_closed_deals_dataset.csv. The raw files are not
committed; only the summaries in real_data/results/ are.

Run: python real_data/run_olist.py   (then CHART_THEME=dark python real_data/run_olist.py for dark charts)
"""
from pathlib import Path
import sys
import duckdb
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
import brand_style as b

RAW, SQL, RES, OUT = HERE / "raw", HERE / "sql", HERE / "results", HERE / "charts"
HL = b.PROJECT["marketing-lead-leakage"]
SRC = "Olist Marketing Funnel (Kaggle), real qualified leads first contacted January to May 2018"
NAMES = {"unknown": "No source recorded", "paid_search": "Paid search", "organic_search": "Organic search",
         "direct_traffic": "Direct visit", "referral": "Referral", "social": "Social media", "email": "Email",
         "other": "Other", "display": "Display ads", "other_publicities": "Other advertising"}


TRAIN_END = "2018-04-01"   # score built on Jan to Mar 2018 leads, tested on Apr to May 2018 leads
SMOOTH = 30                # pulls small sources and pages toward the average so a few lucky wins don't dominate


def run_queries():
    con = duckdb.connect()
    con.execute(f"CREATE TABLE mql AS SELECT * FROM read_csv_auto('{RAW / 'olist_marketing_qualified_leads_dataset.csv'}')")
    con.execute(f"CREATE TABLE deals AS SELECT * FROM read_csv_auto('{RAW / 'olist_closed_deals_dataset.csv'}')")
    RES.mkdir(exist_ok=True)
    out = {}
    for f in sorted(SQL.glob("*.sql")):
        df = con.execute(f.read_text()).df()
        stem = f.stem.split("_", 1)[1]
        df.to_csv(RES / f"{stem}.csv", index=False)
        out[stem] = df
    out["lead_quality_tiers"] = lead_quality_tiers(con)
    return out


def lead_quality_tiers(con):
    """Can a simple score from what is known at first contact (source and landing page) sort leads by quality?

    The score is each landing page's win rate on earlier leads, pulled toward its source's win rate when the page
    has few leads. It is built on January to March 2018 leads only and tested on April and May 2018 leads, so the
    test leads played no part in building it. Test leads are split into five equal groups by score."""
    d = con.execute("""SELECT m.first_contact_date AS contacted, COALESCE(m.origin, 'unknown') AS source,
                              m.landing_page_id AS page, (d.mql_id IS NOT NULL)::INT AS won
                       FROM mql m LEFT JOIN deals d USING (mql_id)
                       WHERE m.first_contact_date >= DATE '2018-01-01'""").df()
    d["contacted"] = pd.to_datetime(d.contacted)
    train, test = d[d.contacted < TRAIN_END], d[d.contacted >= TRAIN_END].copy()
    base = train.won.mean()
    src = train.groupby("source").won.agg(["sum", "size"])
    src_rate = (src["sum"] + SMOOTH * base) / (src["size"] + SMOOTH)
    page = train.groupby(["page", "source"]).won.agg(["sum", "size"]).reset_index()
    page_rate = {(r.page, r.source): (r["sum"] + SMOOTH * src_rate[r.source]) / (r["size"] + SMOOTH)
                 for _, r in page.iterrows()}
    test["score"] = [page_rate.get((p, s), src_rate.get(s, base)) for p, s in zip(test.page, test.source)]
    test["tier"] = pd.qcut(test.score.rank(method="first"), 5, labels=["Bottom fifth", "Fourth", "Middle", "Second", "Top fifth"])
    t = test.groupby("tier", observed=True).won.agg(leads="size", won="sum", win_rate="mean").reset_index()
    t["share_of_wins"] = (t.won / t.won.sum()).round(4)
    t["win_rate"] = t.win_rate.round(4)
    t = t.iloc[::-1].reset_index(drop=True)
    t.to_csv(RES / "lead_quality_tiers.csv", index=False)
    return t


def charts(out):
    OUT.mkdir(exist_ok=True)
    # 1. How fast deals close after first contact
    t = out["days_to_win"]
    labels = ["1 week", "2 weeks", "1 month", "2 months", "3 months"]
    fig, ax = b.chart(height=4.2, label_in=0.0, xaxis="ticks", right_in=0.3)
    b.titles(fig, f"{t.share_of_wins_closed.iloc[1]:.0%} of won deals closed within two weeks of first contact",
             "Real B2B leads: share of all eventual wins closed by each point after the first contact")
    b.vbar(ax, labels, list(t.share_of_wins_closed), {1}, lambda v: f"{v:.0%}", HL, ymax=1.0)
    b.note(ax, 3.0, 1.0, f"the third month adds just {100 * (t.share_of_wins_closed.iloc[4] - t.share_of_wins_closed.iloc[3]):.0f} points",
           ha="center", va="bottom")
    b.credit(fig, SRC)
    b.save(fig, OUT / "01_days_to_win.png")

    # 2. Win rate by source
    s = out["by_source"].query("leads >= 100").reset_index(drop=True)
    fig, ax = b.chart(height=5.2, label_in=1.9)
    b.titles(fig, "The leads most likely to buy had no source recorded",
             "Real B2B leads: share that became a seller on the marketplace, by recorded lead source")
    b.hbar(ax, [NAMES.get(x, x) for x in s.source], list(s.win_rate), {0}, lambda v: f"{v:.0%}", HL, room=0.45,
           sublabels=[f"{n:,} leads" for n in s.leads])
    b.note_after(ax, f"{s.win_rate.iloc[0]:.0%}", "so Marketing can't credit them")
    b.credit(fig, SRC)
    b.save(fig, OUT / "02_win_rate_by_source.png")

    # 3. Landing pages
    p = out["by_landing_page"].reset_index(drop=True)
    fig, ax = b.chart(height=6.4, label_in=1.7)
    b.titles(fig, f"Landing pages turned between {p.win_rate.min():.0%} and {p.win_rate.max():.0%} of their leads into sellers",
             "Real B2B leads: win rate for each landing page with 50 or more leads in 2018")
    b.hbar(ax, [f"Page {i + 1}, {n:,} leads" for i, n in enumerate(p.leads)], list(p.win_rate), {0, 1, 2},
           lambda v: f"{v:.0%}", HL)
    b.credit(fig, SRC)
    b.save(fig, OUT / "03_win_rate_by_landing_page.png")

    # 4. Quality against volume by source
    q = out["quality_vs_volume"].query("leads >= 300").sort_values("share_of_leads", ascending=False).reset_index(drop=True)
    soc = q.set_index("source").loc["social"]
    fig, ax = b.chart(height=5.4, label_in=1.9)
    b.titles(fig, f"Social media brought {soc.share_of_leads:.0%} of leads but only {soc.share_of_wins:.0%} of the deals won",
             "Real B2B leads in 2018: each source's share of leads against its share of wins")
    b.paired_hbar(ax, [NAMES.get(x, x) for x in q.source], list(q.share_of_leads), list(q.share_of_wins),
                  set(q.index[q.source.isin(["social", "email"])]), lambda v: f"{v:.0%}", HL,
                  names=("Leads", "Wins"))
    b.credit(fig, SRC)
    b.save(fig, OUT / "04_quality_vs_volume.png")

    # 5. A simple score sorts new leads
    t = out["lead_quality_tiers"]
    top2 = t.share_of_wins.iloc[:2].sum()
    fig, ax = b.chart(height=4.6, label_in=0.0, xaxis="ticks", right_in=0.3)
    b.titles(fig, f"The top fifth of scored leads won {t.win_rate.iloc[0] / t.win_rate.iloc[-1]:.0f} times as often as the bottom fifth",
             "Real B2B leads from April and May 2018, scored at first contact using January to March results only")
    b.vbar(ax, list(t.tier), list(t.win_rate), {0}, lambda v: f"{v:.0%}", HL, ymax=0.28)
    b.note(ax, 1.55, 0.215, f"the top two fifths hold {top2:.0%} of wins", ha="left", va="center")
    b.credit(fig, SRC)
    b.save(fig, OUT / "05_lead_quality_tiers.png")


def main():
    out = run_queries()
    charts(out)
    f, s, t = out["funnel"].iloc[0], out["by_source"].set_index("source"), out["days_to_win"]
    r, rec = out["reps_days_to_win"], out["won_deal_records"].iloc[0]
    print(f"2018 leads {f.leads:,}, won {f.won:,} ({f.win_rate:.1%})")
    print(f"no source: {s.loc['unknown', 'leads'] / f.leads:.1%} of leads, win rate {s.loc['unknown', 'win_rate']:.1%}")
    print(t.to_string(index=False))
    print(f"reps with 20+ wins: {len(r)}, median days to win {r.median_days_to_win.min():.0f} to {r.median_days_to_win.max():.0f}")
    print(rec.to_string())
    print(out["quality_vs_volume"].to_string(index=False))
    print(out["lead_quality_tiers"].to_string(index=False))


if __name__ == "__main__":
    main()
