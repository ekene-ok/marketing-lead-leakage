-- Lead quality against lead volume: each source's share of 2018 leads next to its share of the deals won,
-- and how long its wins took. A source with a quality index above 1 wins more than its share of leads.
WITH l AS (
  SELECT COALESCE(m.origin, 'unknown') AS source, d.mql_id IS NOT NULL AS won,
         date_diff('day', m.first_contact_date, CAST(d.won_date AS DATE)) AS days_to_win
  FROM mql m LEFT JOIN deals d USING (mql_id)
  WHERE m.first_contact_date >= DATE '2018-01-01'
)
SELECT source,
       count(*)                                                   AS leads,
       sum(won::INT)                                              AS won,
       round(count(*) / sum(count(*)) OVER (), 4)                 AS share_of_leads,
       round(sum(won::INT) / sum(sum(won::INT)) OVER (), 4)       AS share_of_wins,
       round((sum(won::INT) / sum(sum(won::INT)) OVER ()) / (count(*) / sum(count(*)) OVER ()), 2) AS quality_index,
       median(days_to_win)                                        AS median_days_to_win
FROM l
GROUP BY source
ORDER BY leads DESC;
