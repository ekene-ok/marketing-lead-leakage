-- For leads first contacted in 2018 that were won: share of wins closed within each number of days
WITH w AS (
    SELECT DATE_DIFF('day', m.first_contact_date, d.won_date) AS days
    FROM mql m JOIN deals d USING (mql_id)
    WHERE m.first_contact_date >= DATE '2018-01-01'
)
SELECT t.days_since_first_contact,
       ROUND(AVG(CASE WHEN w.days <= t.days_since_first_contact THEN 1.0 ELSE 0 END), 3) AS share_of_wins_closed
FROM w, (VALUES (7), (14), (30), (60), (90)) t(days_since_first_contact)
GROUP BY t.days_since_first_contact
ORDER BY t.days_since_first_contact;
