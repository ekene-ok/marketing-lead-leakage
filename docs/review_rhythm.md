# Running the monthly lead review

A 30-minute meeting each month between the lead performance owner and each sales director. The aim is simple: every marketing lead gets worked, and both teams learn from the ones that don't.

## Before the meeting

- Rebuild the data and pages in the first week of the month: `python src/run_analysis.py`, then `python src/make_reviews.py`
- Send the director their one-page review two working days ahead, so the meeting is for decisions, not reading
- Pull the list of high-intent leads still untouched, by rep, so the director can assign them on the spot

## The meeting (30 minutes)

| Time | What happens | Who leads |
|---|---|---|
| 5 min | The headline: leads never worked and what they were worth | Lead performance owner |
| 10 min | Why: walk the numbers against last year and the company, and ask what the team sees on the ground | Director |
| 10 min | Agree up to three next steps, each with an owner and a date | Both |
| 5 min | What to bring back to Marketing: campaigns, lead types, timing | Director |

## After the meeting

- Send the agreed next steps the same day, in three lines
- Log the feedback for Marketing and share it in the monthly Sales and Marketing leadership meeting
- Open next month's review with last month's steps: done, in progress or dropped, and why

## What good looks like after a quarter

- Every lead reaches a rep: fewer than 1% never routed
- Most leads are worked within a day: at least 70%, up from about half
- Every disqualified lead has a reason, so Marketing can stop paying for leads Sales won't work
- Directors bring the next steps themselves, rather than waiting for the review

## Keeping it useful

- Keep the page to one screen. If a number doesn't lead to a decision, drop it
- Compare a team with itself first, then with the company. Ranking teams against each other in the meeting puts directors on the defensive
- Change the rules in `src/make_reviews.py` when a next step stops being useful, and say why in the commit
