# How much revenue is lost in marketing leads that nobody works?

**In one line:** more than a quarter of marketing leads were never followed up, and they were worth about $7.3M a year in new memberships.

Marketing leads only pay off if Sales acts on them. This project follows a year of leads at Ashgrove Research, a made-up company that sells research memberships. I asked how many leads are never followed up, what they were worth, and which sales teams can recover the most. It ends with a one-page monthly review for each sales director.

## What I found

- **28% of leads were never worked:** 6,836 of 24,000 got no call or email. Judged by similar leads that were followed up, they were worth $4.0M to $8.2M a year
- **Speed matters a lot:** leads worked within an hour became sales opportunities 23% of the time, against 8% for leads left more than three days. Only 3% of leads got that fast reply
- **Two teams hold 41% of the lost value:** Acquisition West and Acquisition US. In West, 12% of leads never even reached a rep
- **Existing members get skipped too:** teams that look after members left 34% of their leads untouched. That includes 27% of members who asked to speak to an analyst, the member lead most likely to buy

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01_value_of_unworked_by_team_dark.png">
  <img alt="Two teams hold 41% of the value in leads nobody worked" src="charts/01_value_of_unworked_by_team.png">
</picture>

**How to read it:** each bar is what a team's untouched leads were likely worth in a year. Green marks the two teams with the most to recover.

## Checked against real data

No company publishes when its reps followed up each lead, so I checked what I could on [8,000 real B2B leads](real_data/README.md) that Olist, a Brazilian marketplace, made public.

- **Leads go cold fast:** 55% of won deals closed within two weeks of first contact, and the third month added only 5 points
- **The best leads had no recorded source:** they became sellers 21% of the time, against about 15% for search, so Marketing couldn't take credit for them

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="real_data/charts/01_days_to_win_dark.png">
  <img alt="55% of won deals closed within two weeks of first contact" src="real_data/charts/01_days_to_win.png">
</picture>

**How to read it:** each bar is the share of all real won deals that had closed by that point after the first contact.

## What I'd do

1. **Make sure every lead reaches a rep.** Add a catch-all owner, so no lead sits without one
2. **Set a one-day follow-up target.** Teams work demo requests, trial sign-ups and analyst requests first, and check the list of untouched leads in each weekly team meeting
3. **Hold a 30-minute monthly review with each sales director**, using the [one-page reviews](reviews/README.md) built from this data, and ask for a reason whenever a lead is turned down

## Why it matters

Working half of the untouched leads, even at the slow-reply rate, adds about $2M a year. The reviews also show Marketing which campaigns bring leads Sales won't work. New reps are where follow-up habits start, so the [onboarding program](https://github.com/ekene-ok/marketing-lead-onboarding) is the follow-on project.

## Words used here

- **Marketing lead:** a person who showed interest through a campaign, such as a webinar or demo request
- **Worked:** a rep called or emailed the lead at least once
- **Reached a rep:** the lead was given to a named salesperson
- **Sales opportunity:** a lead that turns into a real sales conversation about buying
- **Lost value:** the first-year membership revenue the untouched leads would likely have brought in

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### Data

`src/generate_data.py` (seed 2026) writes 24,000 synthetic leads from October 2025 to September 2026 for seven sales teams in two businesses: Acquisition (new members, about $36K first-year value) and Customer (expansion, about $17K). Nine lead types carry their own opportunity rates and chance of being skipped. The planted problems:

- Team-level routing gaps (3% to 12% of leads never routed) and skip rates
- A speed-to-lead effect: the opportunity rate falls to 34% of its best case after three days
- Customer teams skip member leads more often
- Disqualified leads closed with no reason, 15% to 50% by team

### Queries (DuckDB, in `sql/`)

| File | What it answers | Output |
|---|---|---|
| `01_leakage_funnel.sql` | Where leads drop out, from created to won | `results/leakage_funnel.csv` |
| `02_by_team.sql` | Follow-up habits by team | `results/by_team.csv` |
| `03_conversion_by_speed.sql` | Opportunity rate by hours to first touch | `results/conversion_by_speed.csv` |
| `04_value_of_unworked.sql` | Value of never-worked leads by team, three cases | `results/value_of_unworked.csv` |
| `05_value_by_lead_type.sql` | Which lead types are skipped, and their value | `results/value_by_lead_type.csv` |

### Speed to lead in the made-up data

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_conversion_by_speed_dark.png">
  <img alt="Leads worked within an hour convert 2.7 times as often" src="charts/02_conversion_by_speed.png">
</picture>

### How the lost value is estimated

Each never-worked lead gets the opportunity rate of worked leads of the same type, then its business's win rate (26% Acquisition, 41% Customer) and average first-year value of a won membership.

| Case | Opportunity rate used | Value a year |
|---|---|---|
| Low | Leads of that type worked after 3 days | $4.0M |
| Likely | All worked leads of that type | $7.3M |
| High | Leads of that type worked within a day | $8.2M |

Reps may skip leads that look weaker, so the untouched leads could convert below their type's average. Matching on lead type removes the main difference planted in the data. The low case, priced at the late follow-up rate, is the safer figure to put in a business case.

### Detail by team

| Team | Never worked | Never routed | Worked within a day | Disqualified, no reason | Likely value |
|---|---|---|---|---|---|
| Acquisition West | 40% | 12% | 34% | 45% | $1.62M |
| Acquisition US | 28% | 5% | 53% | 26% | $1.34M |
| Customer Mid-market | 45% | 6% | 23% | 50% | $1.14M |
| Acquisition Central | 23% | 4% | 62% | 20% | $1.06M |
| Customer Enterprise | 36% | 3% | 30% | 38% | $0.99M |
| Acquisition East | 16% | 4% | 78% | 16% | $0.80M |
| Customer Public Sector | 17% | 3% | 69% | 20% | $0.34M |

Of leads never routed, 95% were never worked. Across all teams, 28% of disqualified leads had no reason recorded.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03_never_worked_by_lead_type_dark.png">
  <img alt="Reps skip 27% of members who asked to speak to an analyst" src="charts/03_never_worked_by_lead_type.png">
</picture>

### The monthly director reviews

`src/make_reviews.py` builds a one-page review for each team for the latest month ([September 2026](reviews/README.md)): the month against the team's own 12-month average and the company, the likely value of that month's untouched leads, and up to three next steps chosen by simple rules (routing gaps over 5%, untouched high-intent leads, under 60% worked within a day, over 30% disqualified with no reason). [docs/review_rhythm.md](docs/review_rhythm.md) sets out how the 30-minute meeting runs.

### Benchmarks and real data

- The planted speed effect is milder than published research. In a Harvard Business Review audit of 2,241 US companies, firms that tried to reach a lead within an hour were nearly seven times as likely to qualify it as firms that tried an hour later (Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", 2011)
- [real_data/](real_data/README.md) runs six queries on Olist's public Marketing Funnel data (Kaggle). It confirms that wins cluster in the first weeks, that a large share of good leads have no recorded source, and that conversion varies widely by landing page. It can't test follow-up speed directly, because Olist only records won deals

### What would change the answer

- If skipped leads are much weaker than others of their type, the true value sits nearer the low case
- Leads created at the end of September have had less time to be worked, so that month's untouched share is slightly high
- Win rates and membership values come from this data; a real version would use the CRM's closed deals

### How to run it

```bash
pip install -r requirements.txt
python src/generate_data.py        # data/leads.csv
python src/run_analysis.py         # results/
python src/make_charts.py          # charts/
CHART_THEME=dark python src/make_charts.py   # dark-mode charts
python src/make_reviews.py         # reviews/
python -m pytest tests
```

### Limits

- All data is made up; Ashgrove Research is fictional
- "Worked" means at least one call or email, which says nothing about the quality of that follow-up
- Effects are associations in planted data, not a test of what a follow-up target would change

### Tools

SQL (DuckDB), Python (pandas, numpy, matplotlib), pytest. Real-data check on Olist's Marketing Funnel dataset.

</details>

MIT licence. Made by [Ekene Okafor](https://linkedin.com/in/cnokafor).
