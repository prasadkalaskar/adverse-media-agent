-- What did the last 7 days cost, per product, at list price (USD)?

SELECT u.usage_date,
       u.billing_origin_product,
       ROUND(SUM(u.usage_quantity), 2)                      AS dbus,
       ROUND(SUM(u.usage_quantity * lp.pricing.default), 2) AS list_cost_usd
FROM system.billing.usage u
JOIN system.billing.list_prices lp
  ON u.sku_name = lp.sku_name
 AND u.cloud = lp.cloud
 AND u.usage_start_time >= lp.price_start_time
 AND (lp.price_end_time IS NULL OR u.usage_end_time <= lp.price_end_time)
WHERE u.usage_date >= current_date() - 7
GROUP BY ALL
ORDER BY u.usage_date DESC, list_cost_usd DESC;
