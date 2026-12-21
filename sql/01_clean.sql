CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true, types={'created_at':'VARCHAR'});
-- city spellings + UTC (legacy_pos, 'Z') to IST
CREATE OR REPLACE TABLE std AS SELECT * EXCLUDE(city, created_at),
 CASE lower(trim(city)) WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
  WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
  WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
 replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP
  + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts
 FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system)=1;
CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;
CREATE OR REPLACE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund FROM clean WHERE status='REFUNDED' GROUP BY 1;
CREATE OR REPLACE TABLE ex AS SELECT * FROM read_csv('data/experiment_assignment.csv');
CREATE OR REPLACE TABLE o AS SELECT c.order_id,c.customer_id,c.store_id,c.city,c.ts,c.gmv,c.discount,c.delivery_fee,c.promo_code,
 coalesce(r.refund,0) refund, (c.delivered_minutes<=c.promised_minutes) on_time,
 hour(c.ts)<4 night, c.ts>=TIMESTAMP '2026-09-28' post, hour(c.ts) hr,
 date_trunc('week',c.ts)::DATE AS week, e.experiment_group grp,
 (0.22*(c.gmv-c.discount)+c.delivery_fee)::DOUBLE AS net_rev, k.rider_cost_per_order rider, 7.0::DOUBLE AS pack
 FROM clean c LEFT JOIN refunds r USING(order_id) LEFT JOIN ex e USING(customer_id)
 LEFT JOIN read_csv('data/cost_rider_by_hour.csv') k ON k.hour=hour(c.ts) WHERE c.status='DELIVERED';
-- one row per night-enabled store per night since launch, incl. empty ones
CREATE OR REPLACE TABLE store_night AS SELECT s.store_id,s.city,d::DATE night_date,2300.0::DOUBLE AS cost
 FROM read_csv('data/stores.csv') s, range(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-23', INTERVAL 1 DAY) t(d) WHERE s.night_enabled;
