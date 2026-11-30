-- Win rate for each landing page with 50 or more leads in 2018
SELECT m.landing_page_id                                                     AS landing_page,
       COUNT(*)                                                              AS leads,
       ROUND(AVG(CASE WHEN d.mql_id IS NOT NULL THEN 1.0 ELSE 0 END), 4)     AS win_rate
FROM mql m LEFT JOIN deals d USING (mql_id)
WHERE m.first_contact_date >= DATE '2018-01-01'
GROUP BY m.landing_page_id
HAVING COUNT(*) >= 50
ORDER BY win_rate DESC;
