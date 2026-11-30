-- What the leads nobody worked could have been worth in a year, in three cases.
-- Each never-worked lead gets the opportunity rate of worked leads of the same type:
--   low    = leads worked after 3 days (what a late, half-hearted follow-up gets)
--   likely = all worked leads of that type
--   high   = leads worked within a day
-- then the business's win rate and average first-year value of a won membership.
WITH rates AS (
    SELECT lead_type,
           AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END) FILTER (WHERE hours_to_first_touch > 72)  AS opp_low,
           AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END)                                           AS opp_likely,
           AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END) FILTER (WHERE hours_to_first_touch <= 24) AS opp_high
    FROM leads WHERE hours_to_first_touch IS NOT NULL
    GROUP BY lead_type
),
money AS (
    SELECT business,
           AVG(CASE WHEN won THEN 1.0 ELSE 0 END) FILTER (WHERE opportunity) AS win_rate,
           AVG(won_value) FILTER (WHERE won)                                AS avg_won_value
    FROM leads GROUP BY business
),
unworked AS (
    SELECT l.team, l.business, l.lead_type, l.routed, r.opp_low, r.opp_likely, r.opp_high, m.win_rate, m.avg_won_value
    FROM leads l JOIN rates r USING (lead_type) JOIN money m USING (business)
    WHERE l.hours_to_first_touch IS NULL
)
SELECT team,
       business,
       COUNT(*)                                                            AS never_worked,
       SUM(CASE WHEN NOT routed THEN 1 ELSE 0 END)                         AS never_routed,
       ROUND(SUM(opp_low    * win_rate * avg_won_value))                   AS value_low,
       ROUND(SUM(opp_likely * win_rate * avg_won_value))                   AS value_likely,
       ROUND(SUM(opp_high   * win_rate * avg_won_value))                   AS value_high
FROM unworked
GROUP BY team, business
ORDER BY value_likely DESC;
