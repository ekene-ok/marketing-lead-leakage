-- Follow-up habits for each sales team
SELECT team,
       business,
       COUNT(*)                                                                    AS leads,
       ROUND(AVG(CASE WHEN NOT routed THEN 1.0 ELSE 0 END), 3)                     AS share_unrouted,
       ROUND(AVG(CASE WHEN hours_to_first_touch IS NULL THEN 1.0 ELSE 0 END), 3)   AS share_never_worked,
       ROUND(MEDIAN(hours_to_first_touch), 1)                                      AS median_hours_to_first_touch,
       ROUND(AVG(CASE WHEN hours_to_first_touch <= 24 THEN 1.0 ELSE 0 END), 3)     AS share_worked_within_a_day,
       ROUND(AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END), 3)                    AS opportunity_rate,
       ROUND(SUM(CASE WHEN disposition = 'Disqualified' AND disqualify_reason IS NULL THEN 1.0 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN disposition = 'Disqualified' THEN 1 ELSE 0 END), 0), 3) AS share_disqualified_no_reason
FROM leads
GROUP BY team, business
ORDER BY business, team;
