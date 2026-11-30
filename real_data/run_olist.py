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
    return out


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


if __name__ == "__main__":
    main()
