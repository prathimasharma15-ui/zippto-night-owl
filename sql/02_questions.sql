-- Q1
SELECT count(*) delivered FROM o;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM o WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100*avg(night::INT),3) night_share_pct FROM o WHERE post;
-- Q4
SELECT night, round(avg(gmv),2) aov FROM o WHERE post GROUP BY 1 ORDER BY 1;
-- Q5
SELECT night, round(100*avg(on_time::INT),3) on_time_pct FROM o WHERE post GROUP BY 1 ORDER BY 1;
-- Q6
SELECT night, round((sum(net_rev-rider-pack) - CASE WHEN night THEN (SELECT sum(cost) FROM store_night) ELSE 0 END)/count(*),2) cm_per_order FROM o WHERE post GROUP BY night ORDER BY 1;
-- Q7
WITH a AS (SELECT city,sum(net_rev-rider-pack) v,count(*) n FROM o WHERE post AND night GROUP BY 1), b AS (SELECT city,sum(cost) c FROM store_night GROUP BY 1)
SELECT city, round((v-c)/n,2) cm_per_night_order FROM a JOIN b USING(city) ORDER BY 2;
-- Q8
SELECT round(100*avg((n>=2)::INT),3) repeat_pct FROM (SELECT customer_id,count(*) n FROM o WHERE post AND night GROUP BY 1);
-- Q9
SELECT night, round(100*sum(refund)/sum(gmv),3) refund_pct FROM o WHERE post GROUP BY 1 ORDER BY 1;
-- Q10
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) duplicates_removed;
-- Q11
SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT e.customer_id,e.experiment_group g,count(o.order_id) n FROM ex e LEFT JOIN o ON o.customer_id=e.customer_id AND o.post AND o.night GROUP BY 1,2),
m AS (SELECT avg(n) FILTER (g='free_delivery') free, avg(n) FILTER (g='control') control FROM u)
SELECT round(free,4) free, round(control,4) control, round(100*(free/control-1),2) lift_pct FROM m;
