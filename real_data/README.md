# Checking the findings against real leads

The main project uses made-up data, because no company publishes when its reps followed up each lead. This folder checks what it can against real data: Olist's public Marketing Funnel dataset of about 8,000 B2B leads. They are businesses that asked to sell on Olist, a Brazilian online marketplace, between mid-2017 and mid-2018, plus the deals that were won.

## What the real data shows

- **Most deals close fast, or not at all:** 55% of won deals closed within two weeks of first contact, and 82% within two months. The third month added only 5 points. Leads that aren't worked early rarely come back
- **The best leads had no recorded source:** 14% of 2018 leads had no source recorded, and they became sellers 21% of the time, against about 15% for search. Marketing couldn't take credit for its best leads, or spend more on whatever brought them
- **Landing pages differ a lot:** among pages with 50 or more leads, win rates ran from 3% to 23%. Three pages turned more than a fifth of their leads into sellers
- **Won deals are thinly recorded:** 95% have no monthly revenue and 92% no catalog size. Nobody could value these deals from the records

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_win_rate_by_source_dark.png">
  <img alt="The leads most likely to buy had no source recorded" src="charts/02_win_rate_by_source.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03_win_rate_by_landing_page_dark.png">
  <img alt="Landing pages turned between 3% and 23% of their leads into sellers" src="charts/03_win_rate_by_landing_page.png">
</picture>

## How it fits the main project

| Main project (made-up) | Real data (Olist) |
|---|---|
| Slow follow-up loses deals: leads worked within an hour convert 2.7 times as often as leads left 3 days | Wins cluster early: over half within two weeks, few after two months. Olist doesn't record follow-up times, so speed itself can't be tested |
| Teams differ a lot in how they work leads | 14 reps with 20 or more wins took a typical 9 to 41 days to close, most between 9 and 18 |
| Disqualified leads without a reason stop Marketing learning | Won deals without revenue or size recorded stop anyone valuing the pipeline |

## What it can't show

- Olist only records won deals, so there is no way to see which lost leads were ever contacted
- Win rates only use leads first contacted from January 2018, because the sales team's first wins date from December 2017. Earlier leads would look worse for reasons that have nothing to do with the leads
- Leads from May 2018 had less time to close before the data ends in November 2018, so their win rate is a little low

## How to run it

1. Download the two files from [Marketing Funnel by Olist on Kaggle](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) into `real_data/raw/`: `olist_marketing_qualified_leads_dataset.csv` and `olist_closed_deals_dataset.csv`
2. Run `python real_data/run_olist.py`, then `CHART_THEME=dark python real_data/run_olist.py` for the dark-mode charts

The queries are in `real_data/sql/` and the summaries in `real_data/results/`. The raw files are not stored here; they belong to Olist, who published them on Kaggle.
