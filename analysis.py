import duckdb, numpy as np, pandas as pd
from scipy import stats
from run import db
q=lambda s: db.sql(s).df()
SC="(SELECT sum(cost) FROM store_night)"
print("M2 hour band x city, CM/order (night includes store cost by city)")
h=q("""WITH s AS (SELECT city,sum(cost) c FROM store_night GROUP BY 1),
n AS (SELECT city,count(*) nn FROM o WHERE post AND night GROUP BY 1)
SELECT CASE WHEN hr<2 THEN '00-02' WHEN hr<4 THEN '02-04' WHEN hr<8 THEN '04-08' WHEN hr<12 THEN '08-12' WHEN hr<17 THEN '12-17' WHEN hr<22 THEN '17-22' ELSE '22-24' END band,
city, count(*) orders, avg(gmv) gmv, avg(discount) disc, avg(delivery_fee) fee, avg(net_rev) net_rev, avg(rider) rider, avg(pack) pack,
avg(CASE WHEN night THEN c/nn ELSE 0 END) store, avg(net_rev-rider-pack-CASE WHEN night THEN c/nn ELSE 0 END) cm
FROM o JOIN s USING(city) JOIN n USING(city) WHERE post GROUP BY ALL ORDER BY 1,2""")
print(h.round(1).to_string(index=False)); h.to_csv('data/unit_economics.csv',index=False)
print(q("SELECT night,avg(gmv) gmv,avg(discount) disc,avg(delivery_fee) fee,avg(net_rev) nr,avg(rider) rider,avg(net_rev-rider-pack) cm_before_store,count(*) n FROM o WHERE post GROUP BY 1").T)
print(q(f"SELECT grp,avg(net_rev-rider-pack) var_cm, count(*) n FROM o WHERE post AND night GROUP BY 1"))
# experiment: one row per assigned user
u=q("""SELECT e.customer_id,e.experiment_group g,c.city,c.signup_date,
count(o.order_id) FILTER (post AND night) n_orders,
count(o.order_id) FILTER (post AND NOT night) d_orders,
count(o.order_id) FILTER (NOT post) pre_orders,
coalesce(sum(gmv) FILTER (NOT post),0) pre_gmv,
coalesce(sum(gmv) FILTER (post AND night),0) n_gmv,
coalesce(sum(net_rev-rider-pack) FILTER (post AND night),0) n_cm,
coalesce(sum(net_rev-rider-pack) FILTER (post),0) all_cm
FROM ex e JOIN read_csv('data/customers.csv') c USING(customer_id) LEFT JOIN o USING(customer_id) GROUP BY ALL ORDER BY 1""")
u['conv']=(u.n_orders>0).astype(float)
T,C=u[u.g=='free_delivery'],u[u.g=='control']
print("SRM p",stats.chisquare([len(T),len(C)]).pvalue,len(T),len(C))
for m in ['pre_orders','pre_gmv']: print("balance",m,T[m].mean(),C[m].mean(),stats.ttest_ind(T[m],C[m],equal_var=False).pvalue)
print("balance city p",stats.chi2_contingency(pd.crosstab(u.g,u.city)).pvalue,"signup p",stats.ks_2samp(pd.to_datetime(T.signup_date).astype('int64'),pd.to_datetime(C.signup_date).astype('int64')).pvalue)
res=[]
def add(name,t,c,d,se):
    res.append((name,c,t,d,d-1.96*se,d+1.96*se,100*d/c,2*stats.norm.sf(abs(d/se))))
def mean(name,m):
    t,c=T[m],C[m]; add(name,t.mean(),c.mean(),t.mean()-c.mean(),np.sqrt(t.var()/len(t)+c.var()/len(c)))
def ratio(name,num,den):  # delta method, user is the unit
    def f(x):
        r=x[num].sum()/x[den].sum(); z=x[num]-r*x[den]
        return r, z.var()/len(x)/x[den].mean()**2
    (rt,vt),(rc,vc)=f(T),f(C); add(name,rt,rc,rt-rc,np.sqrt(vt+vc))
mean('night conversion','conv'); mean('night orders/user','n_orders'); ratio('night AOV','n_gmv','n_orders')
ratio('night CM/order pre-store','n_cm','n_orders'); mean('night CM/user pre-store','n_cm'); mean('day orders/user','d_orders'); mean('total CM/user','all_cm')
r=pd.DataFrame(res,columns='metric control free diff lo hi lift_pct p'.split()); print(r.round(4).to_string(index=False)); r.to_csv('data/experiment.csv',index=False)
# novelty: weekly night orders per user
rows=[]
ids=u[['customer_id','g']]
w=q("SELECT customer_id,week,count(*) n FROM o WHERE post AND night GROUP BY 1,2")
for wk,x in w.groupby('week'):
    m=ids.merge(x,on='customer_id',how='left').fillna({'n':0})
    t,c=m[m.g=='free_delivery'].n,m[m.g=='control'].n
    d=t.mean()-c.mean(); se=np.sqrt(t.var()/len(t)+c.var()/len(c))
    rows.append((wk.date(),c.mean(),t.mean(),100*d/c.mean(),100*(d-1.96*se)/c.mean(),100*(d+1.96*se)/c.mean()))
n=pd.DataFrame(rows,columns='week control free lift_pct lo hi'.split()); print(n.round(4).to_string(index=False)); n.to_csv('data/novelty.csv',index=False)
print("novelty slope/week",stats.linregress(range(len(n)),n.lift_pct))
# habit: day orders, night adopters vs not, pre vs post (control only, observational)
c2=C.assign(a=C.conv); print("habit DiD per week",c2.groupby('a')[['pre_orders','d_orders']].mean()/8, c2.a.value_counts())
wk=q("SELECT week,night,count(*) n FROM o WHERE post GROUP BY ALL ORDER BY ALL"); print(wk[wk.night].to_string(index=False))
# forecast: linear trend on last 6 weeks of night orders
y=wk[wk.night].n.values.astype(float); x=np.arange(len(y)); k=6
f=stats.linregress(x[-k:],y[-k:]); fx=np.arange(len(y),len(y)+4); p=f.intercept+f.slope*fx
s=np.std(y[-k:]-(f.intercept+f.slope*x[-k:]),ddof=2); hw=stats.t.ppf(.975,k-2)*s*np.sqrt(1+1/k+(fx-x[-k:].mean())**2/((x[-k:]-x[-k:].mean())**2).sum())
fc=pd.DataFrame({'week':pd.date_range('2026-11-23',periods=4,freq='7D').date,'forecast':p,'lo':p-hw,'hi':p+hw}); print(fc.round(0)); fc.to_csv('data/forecast.csv',index=False)
