-- Qualified leads from January 2018 on (the sales team's first wins date from December 2017),
-- and how many became sellers on the marketplace
SELECT COUNT(*)                                              AS leads,
       SUM(CASE WHEN d.mql_id IS NOT NULL THEN 1 ELSE 0 END) AS won,
       ROUND(AVG(CASE WHEN d.mql_id IS NOT NULL THEN 1.0 ELSE 0 END), 4) AS win_rate
FROM mql m LEFT JOIN deals d USING (mql_id)
WHERE m.first_contact_date >= DATE '2018-01-01';
