-- Typical days from first contact to a win, for each sales development rep with 20 or more wins (all years)
SELECT d.sdr_id                                                              AS rep,
       COUNT(*)                                                              AS wins,
       MEDIAN(DATE_DIFF('day', m.first_contact_date, d.won_date))            AS median_days_to_win
FROM mql m JOIN deals d USING (mql_id)
GROUP BY d.sdr_id
HAVING COUNT(*) >= 20
ORDER BY median_days_to_win;
