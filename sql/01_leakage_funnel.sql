-- Where marketing leads drop out, from creation to a won membership, for each business and in total
WITH stages AS (
    SELECT business,
           COUNT(*)                                                   AS created,
           SUM(CASE WHEN routed THEN 1 ELSE 0 END)                    AS routed_to_owner,
           SUM(CASE WHEN hours_to_first_touch IS NOT NULL THEN 1 ELSE 0 END)  AS worked,
           SUM(CASE WHEN hours_to_first_touch <= 24 THEN 1 ELSE 0 END)        AS worked_within_a_day,
           SUM(CASE WHEN opportunity THEN 1 ELSE 0 END)               AS opportunity,
           SUM(CASE WHEN won THEN 1 ELSE 0 END)                       AS won
    FROM leads
    GROUP BY ROLLUP (business)
)
SELECT COALESCE(business, 'All') AS business, * EXCLUDE (business)
FROM stages
ORDER BY business = 'All', business;
