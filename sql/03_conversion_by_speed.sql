-- How often a worked lead becomes an opportunity, by how fast it was first worked
SELECT CASE WHEN hours_to_first_touch <= 1  THEN '1. Within 1 hour'
            WHEN hours_to_first_touch <= 4  THEN '2. 1 to 4 hours'
            WHEN hours_to_first_touch <= 24 THEN '3. 4 to 24 hours'
            WHEN hours_to_first_touch <= 72 THEN '4. 1 to 3 days'
            ELSE '5. Over 3 days' END                         AS speed,
       COUNT(*)                                                AS leads,
       ROUND(AVG(CASE WHEN opportunity THEN 1.0 ELSE 0 END), 3) AS opportunity_rate
FROM leads
WHERE hours_to_first_touch IS NOT NULL
GROUP BY speed
ORDER BY speed;
