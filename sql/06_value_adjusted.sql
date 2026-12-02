-- Value of untouched leads, matched on what a rep could see about the lead as well as its type:
-- the contact's seniority and whether they used a work or personal email. Reps skip weaker-looking leads,
-- so matching on these signals removes part of the gap between skipped and worked leads.
WITH cell AS (
    SELECT lead_type, contact_level, email_type,
           AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END) AS opp_rate, COUNT(*) AS worked_leads
    FROM leads WHERE hours_to_first_touch IS NOT NULL
    GROUP BY lead_type, contact_level, email_type
),
typ AS (
    SELECT lead_type, AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END) AS opp_rate
    FROM leads WHERE hours_to_first_touch IS NOT NULL GROUP BY lead_type
),
money AS (
    SELECT business,
           AVG(CASE WHEN won THEN 1.0 ELSE 0 END) FILTER (WHERE opportunity) AS win_rate,
           AVG(won_value) FILTER (WHERE won)                                AS avg_won_value
    FROM leads GROUP BY business
)
SELECT l.team, l.business,
       COUNT(*)                                                                         AS never_worked,
       ROUND(SUM(t.opp_rate * m.win_rate * m.avg_won_value))                            AS value_type_only,
       -- fall back to the type rate where fewer than 30 worked leads share the signals
       ROUND(SUM(CASE WHEN c.worked_leads >= 30 THEN c.opp_rate ELSE t.opp_rate END
                 * m.win_rate * m.avg_won_value))                                       AS value_matched
FROM leads l
JOIN typ t USING (lead_type)
JOIN money m USING (business)
LEFT JOIN cell c USING (lead_type, contact_level, email_type)
WHERE l.hours_to_first_touch IS NULL
GROUP BY l.team, l.business
ORDER BY value_matched DESC;
