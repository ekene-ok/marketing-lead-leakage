# How much revenue is lost in marketing leads that nobody works?

**In one line:** more than a quarter of marketing leads were never followed up. They were worth about \$5.6M a year, not the \$7.8M a simple estimate gives, and the best fix is about three more reps.

This project follows a year of marketing leads at Ashgrove Research, a made-up company that sells research memberships. I asked how many leads are never followed up, what they were really worth, and what it would take to work them.

## What I found

- **28% of leads were never worked:** 6,707 of 24,000 got no call or email
- **The simple estimate runs 38% high.** Reps skip the leads that look weakest, such as junior contacts and personal emails. Adjusted, skipped leads were worth about \$5.6M a year (\$4.6M to \$6.6M)
- **Speed matters a lot:** leads worked within an hour became sales opportunities 22% of the time, against 8% for leads left more than three days
- **Two teams hold 41% of the lost value:** Acquisition West and Acquisition US. In West, 11% of leads never even reached a rep
- **"Work every lead" can backfire.** Without more people, every first reply slows down and the leads reps already work convert less

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/04_capacity_plans_dark.png">
  <img alt="Three more reps beat re-ranking; stretching today's team risks a loss" src="charts/04_capacity_plans.png">
</picture>

**How to read it:** each dot is a plan's likely yearly value, and the line is its low to high range. The grey range crosses zero, so that plan could lose money.

## Checked against real data

No company publishes when its reps followed up each lead, so I checked what I could on [8,000 real B2B leads](real_data/README.md) that Olist, a Brazilian marketplace, made public.

- **Leads go cold fast:** 55% of won deals closed within two weeks of first contact, and the third month added only 5 points
- **The best leads had no recorded source:** they became sellers 21% of the time, against about 15% for search, so Marketing couldn't take credit for them
- **More leads isn't better leads:** social media brought 18% of leads but only 8% of wins. A simple score from source and landing page, known at first contact, picked out a top fifth that won 4 times as often as the bottom fifth

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="real_data/charts/01_days_to_win_dark.png">
  <img alt="55% of won deals closed within two weeks of first contact" src="real_data/charts/01_days_to_win.png">
</picture>

**How to read it:** each bar is the share of all real won deals that had closed by that point after the first contact.

## What I'd do

1. **Re-rank leads now:** work the most promising leads first, such as demo requests and senior contacts. That is worth about \$2.7M a year at no cost
2. **Add about three reps** for the rest. They cost about \$277K a year and lift the total to about \$5.4M after cost
3. **Make sure every lead reaches a rep,** set a one-day follow-up target, and hold a 30-minute [monthly review](reviews/README.md) with each sales director
4. **Test the skipped leads:** for about two months, send every lead untouched after three days to one rep, to see how much weaker they really are

## Why it matters

Hiring holds up even if skipped leads are much weaker than they look, because three reps cost far less than the low case. The test sharpens the forecast; the decision stands either way. The [onboarding program](https://github.com/ekene-ok/marketing-lead-onboarding) is the follow-on project.

## Words used here

- **Marketing lead:** a person who showed interest through a campaign, such as a webinar or demo request
- **Worked:** a rep called or emailed the lead at least once
- **Reached a rep:** the lead was given to a named salesperson
- **Sales opportunity:** a lead that turns into a real sales conversation about buying

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### Data

`src/generate_data.py` (seed 2026) writes 24,000 synthetic leads from October 2025 to September 2026 for seven sales teams in two businesses: Acquisition (new members, about $36K first-year value) and Customer (expansion, about $17K). Nine lead types carry their own opportunity rates and chance of being skipped. The planted problems:

- Team-level routing gaps (3% to 12% of leads never routed) and skip rates
- A speed-to-lead effect: the opportunity rate falls to 34% of its best case after three days
- Customer teams skip member leads more often
- Disqualified leads closed with no reason, 15% to 50% by team
- Selection on quality: each lead has a hidden quality. Reps see part of it (contact seniority, work or personal email) and skip weaker-looking leads more often, and higher-quality leads convert more. `data/_truth.csv` holds what each untouched lead would really have been worth at its team's usual speed; only the tests read it

### Queries (DuckDB, in `sql/`)

| File | What it answers | Output |
|---|---|---|
| `01_leakage_funnel.sql` | Where leads drop out, from created to won | `results/leakage_funnel.csv` |
| `02_by_team.sql` | Follow-up habits by team | `results/by_team.csv` |
| `03_conversion_by_speed.sql` | Opportunity rate by hours to first touch | `results/conversion_by_speed.csv` |
| `04_value_of_unworked.sql` | Value of never-worked leads by team, three cases | `results/value_of_unworked.csv` |
| `05_value_by_lead_type.sql` | Which lead types are skipped, and their value | `results/value_by_lead_type.csv` |
| `06_value_adjusted.sql` | Value of never-worked leads matched on type, seniority and email type | `results/value_adjusted.csv` |

### Speed to lead in the made-up data

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_conversion_by_speed_dark.png">
  <img alt="Leads worked within an hour convert 2.9 times as often" src="charts/02_conversion_by_speed.png">
</picture>

### How the lost value is estimated

**First-order estimate.** Each never-worked lead gets the opportunity rate of worked leads of the same type, then its business's win rate and average first-year value of a won membership.

| Case | Opportunity rate used | Value a year |
|---|---|---|
| Low | Leads of that type worked after 3 days | \$4.3M |
| Likely | All worked leads of that type | \$7.8M |
| High | Leads of that type worked within a day | \$8.7M |

**Second-order correction: reps don't skip at random.** They skip the leads that look weaker. 36% of untouched leads used a personal email, against 20% of worked leads; 18% were senior contacts, against 32%. So "like similar worked leads" values them as if they were the leads reps chose to work.

The correction has three steps:

1. **Match on what reps can see.** Each untouched lead gets the opportunity rate of worked leads with the same type, contact seniority and email type (falling back to type where fewer than 30 match): \$6.89M
2. **Use the team's own speed.** Matched leads were worked at a mix of speeds, so each is rescaled to its team's usual time to first touch, using how each speed band converts against its lead type's average: \$6.62M
3. **Allow for what reps see and the data doesn't** (tone of the enquiry, company fit). Untouched leads convert at 70% to 100% of similar-looking worked leads, likely 85%: **\$4.64M to \$6.62M, likely \$5.63M**

The first-order likely figure overstates the corrected one by 38%. The data was made up with the true value planted at \$5.30M, inside the corrected range and well below \$7.8M.

### Capacity: what it takes to work more leads

Working the 6,707 untouched leads takes rep time: about 0.75 hours each (0.5 to 1.0), or about 2.8 more reps at 1,800 hours a year, at \$55 an hour loaded (\$45 to \$65).

| Plan | Likely net value a year | Low to high |
|---|---|---|
| Add about three reps and work every lead | \$5.35M | \$4.20M to \$6.47M |
| Re-rank leads within each team's current capacity | \$2.70M | \$1.89M to \$3.51M |
| Make today's reps work every lead | \$2.76M | -\$0.57M to \$5.03M |

- **Re-ranking** keeps each team's number of worked leads the same, but works the ones with the best expected value first, judged on type, seniority and email type. It is free and can start this month
- **Stretching today's reps** works every lead, but every first reply takes 1.4 to 3 times as long (likely 2 times). Leads they already work slip into slower bands and convert less. In the slowest case that costs more than the new leads bring in
- **Adding reps** is worth the most. One assumption decides its size: how much weaker skipped leads are (\$4.4M to \$6.3M as it moves from 70% to 100%). Rep hours per lead and hourly cost move it by under \$0.2M each, so the hiring decision holds across the range

### Measuring how much weaker skipped leads are

For about two months, route every lead still untouched after three days (about 559 a month) to one rep, and compare their opportunity rate with the matched prediction. To tell 70% from 100% with 80% power needs about 1,273 leads, or 2.3 months. These leads would otherwise go unworked, so the test costs only that rep's time.

### Detail by team

| Team | Never worked | Never routed | Worked within a day | Disqualified, no reason | First-order value | Adjusted value |
|---|---|---|---|---|---|---|
| Acquisition West | 38% | 11% | 34% | 45% | \$1.64M | \$1.26M |
| Acquisition US | 27% | 5% | 54% | 23% | \$1.42M | \$1.06M |
| Acquisition Central | 24% | 4% | 62% | 20% | \$1.15M | \$0.87M |
| Customer Mid-market | 42% | 8% | 24% | 50% | \$1.18M | \$0.76M |
| Customer Enterprise | 36% | 4% | 31% | 40% | \$1.12M | \$0.70M |
| Acquisition East | 16% | 4% | 77% | 14% | \$0.86M | \$0.65M |
| Customer Public Sector | 18% | 3% | 69% | 18% | \$0.39M | \$0.33M |

The adjustment hits the slow Customer teams hardest: their untouched leads look weaker, and they reply slowly even to the leads they work.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01_value_of_unworked_by_team_dark.png">
  <img alt="Two teams hold 41% of the value in leads nobody worked" src="charts/01_value_of_unworked_by_team.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/05_skipped_leads_look_weaker_dark.png">
  <img alt="Reps skip the leads that look weaker, so the first estimate ran high" src="charts/05_skipped_leads_look_weaker.png">
</picture>

Of leads never routed, 96% were never worked. Across all teams, 27% of disqualified leads had no reason recorded.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03_never_worked_by_lead_type_dark.png">
  <img alt="Reps skip 26% of members who asked to speak to an analyst" src="charts/03_never_worked_by_lead_type.png">
</picture>

### The monthly director reviews

`src/make_reviews.py` builds a one-page review for each team for the latest month ([September 2026](reviews/README.md)): the month against the team's own 12-month average and the company, the likely value of that month's untouched leads (adjusted the same way as above), and up to three next steps chosen by simple rules (routing gaps over 5%, untouched high-intent leads, under 60% worked within a day, over 30% disqualified with no reason). [docs/review_rhythm.md](docs/review_rhythm.md) sets out how the 30-minute meeting runs.

### Benchmarks and real data

- The planted speed effect is milder than published research. In a Harvard Business Review audit of 2,241 US companies, firms that tried to reach a lead within an hour were nearly seven times as likely to qualify it as firms that tried an hour later (Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", 2011)
- [real_data/](real_data/README.md) runs seven queries and a lead quality test on Olist's public Marketing Funnel data (Kaggle). It confirms that wins cluster in the first weeks, that a large share of good leads have no recorded source, and that conversion varies widely by landing page and source. A score built on January to March leads sorted April and May leads well (top fifth 21% win rate, bottom fifth 5%). It can't test follow-up speed directly, because Olist only records won deals

### What would change the answer

- **Skipped leads much weaker than they look:** the value falls toward \$4.6M. The skip-queue test above measures this
- **Replies slowing more than three times over** if reps must work every lead: that plan turns negative
- **Rep hours per lead above an hour:** the added-reps plan costs more, but still nets over \$4M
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
- The correction for unseen differences is a stated range, not an estimate. Only a test like the one above can pin it down

### Tools

SQL (DuckDB), Python (pandas, numpy, matplotlib), pytest. Real-data check on Olist's Marketing Funnel dataset.

</details>

MIT licence. Made by [Ekene Okafor](https://linkedin.com/in/cnokafor).
