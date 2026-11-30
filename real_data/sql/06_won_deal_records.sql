-- How complete the records of won deals are
SELECT COUNT(*)                                                                            AS won_deals,
       ROUND(AVG(CASE WHEN COALESCE(declared_monthly_revenue, 0) = 0 THEN 1.0 ELSE 0 END), 3) AS share_no_revenue,
       ROUND(AVG(CASE WHEN declared_product_catalog_size IS NULL THEN 1.0 ELSE 0 END), 3)      AS share_no_catalog_size,
       ROUND(AVG(CASE WHEN has_company IS NULL THEN 1.0 ELSE 0 END), 3)                        AS share_no_company_flag,
       ROUND(AVG(CASE WHEN lead_behaviour_profile IS NULL THEN 1.0 ELSE 0 END), 3)             AS share_no_behaviour_profile
FROM deals;
