import duckdb
db=duckdb.connect()
db.execute(open('sql/01_clean.sql').read())
for q in open('sql/02_questions.sql').read().split('-- Q')[1:]:
    n,sql=q.split('\n',1); print('Q'+n); print(db.sql(sql.strip().rstrip(';')).df().to_string(index=False))
db.execute("COPY o TO 'data/orders_clean.parquet'"); db.execute("COPY store_night TO 'data/store_night.parquet'")
if __name__=='__main__':
    for n,s in [('raw rows','SELECT count(*) FROM raw'),('after dedup','SELECT count(*) FROM dedup'),('test rows','SELECT count(*) FROM dedup WHERE is_test'),
     ('clean rows','SELECT count(*) FROM clean'),('status','SELECT status,count(*) FROM clean GROUP BY 1'),('UTC/IST dup mismatch','SELECT count(*) FROM (SELECT order_id FROM std GROUP BY 1 HAVING count(DISTINCT ts)>1 OR count(DISTINCT city)>1)'),
     ('orphan refunds','SELECT count(*) FROM refunds r ANTI JOIN o USING(order_id)'),('range','SELECT min(ts),max(ts) FROM o'),('city raw variants','SELECT count(DISTINCT city) FROM raw'),
     ('store city mismatch',"SELECT count(*) FROM o JOIN read_csv('data/stores.csv') s USING(store_id) WHERE s.city<>o.city"),
     ('night orders non-night store',"SELECT count(*) FROM o JOIN read_csv('data/stores.csv') s USING(store_id) WHERE post AND night AND NOT night_enabled"),
     ('night margin if refunds deducted','SELECT (sum(net_rev-rider-pack-0.22*refund)-(SELECT sum(cost) FROM store_night))/count(*) , (sum(net_rev-rider-pack-refund)-(SELECT sum(cost) FROM store_night))/count(*) FROM o WHERE post AND night'),
     ('fee by group',"SELECT grp,night,post,avg(delivery_fee) FROM o GROUP BY ALL ORDER BY ALL")]:
        print(n,db.sql(s).fetchall())
