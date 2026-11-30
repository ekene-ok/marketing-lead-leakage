-- Which kinds of lead are left unworked, and what they could be worth (likely case)
WITH rates AS (
    SELECT lead_type, AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END) AS opp_likely
    FROM leads WHERE hours_to_first_touch IS NOT NULL GROUP BY lead_type
),
money AS (
    SELECT business,
           AVG(CASE WHEN won THEN 1.0 ELSE 0 END) FILTER (WHERE opportunity) AS win_rate,
           AVG(won_value) FILTER (WHERE won)                                AS avg_won_value
    FROM leads GROUP BY business
)
SELECT l.business, l.lead_type,
       COUNT(*)                                                           AS leads,
       ROUND(AVG(CASE WHEN l.hours_to_first_touch IS NULL THEN 1.0 ELSE 0 END), 3) AS share_never_worked,
       ROUND(SUM(CASE WHEN l.hours_to_first_touch IS NULL THEN r.opp_likely * m.win_rate * m.avg_won_value ELSE 0 END)) AS value_likely
FROM leads l JOIN rates r USING (lead_type) JOIN money m USING (business)
GROUP BY l.business, l.lead_type
ORDER BY value_likely DESC;
