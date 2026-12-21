import pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
@st.cache_data
def load():
    o=pd.read_parquet("data/orders_clean.parquet"); s=pd.read_parquet("data/store_night.parquet")
    s["night_date"]=pd.to_datetime(s.night_date)
    o["week"]=pd.to_datetime(o.week).dt.date
    o["band"]=pd.cut(o.hr,[0,2,4,8,12,17,22,24],right=False,labels=["00-02","02-04","04-08","08-12","12-17","17-22","22-24"]).astype(str)
    # night store cost: spread over that city-week's night orders
    s["week"]=(s.night_date-pd.to_timedelta(s.night_date.dt.weekday,unit="D")).dt.date
    cost=s.groupby(["city","week"]).cost.sum(); n=o[o.night&o.post].groupby(["city","week"]).size()
    per=(cost/n).rename("store_cost").reset_index()
    o=o.merge(per,on=["city","week"],how="left")
    o["store_cost"]=o.store_cost.where(o.night&o.post,0).fillna(0)
    o["cm"]=o.net_rev-o.rider-o.pack-o.store_cost
    return o
o=load()
st.title("Zippto Night Owl: do late-night orders make money?")
f=o
since=st.sidebar.toggle("Since launch only (28 Sep)",True)
if since: f=f[f.post]
for col,label in [("city","City"),("band","Hour band (IST)"),("week","Week starting"),("grp","Experiment group")]:
    pick=st.sidebar.multiselect(label,sorted(f[col].dropna().unique()))
    if pick: f=f[f[col].isin(pick)]
if f.empty: st.warning("No orders match these filters."); st.stop()
rep=(f.groupby("customer_id").size()>=2).mean()
m=[("Orders",f"{len(f):,}"),("GMV",f"₹{f.gmv.sum()/1e6:,.2f}M"),("AOV",f"₹{f.gmv.mean():,.0f}"),
   ("Margin / order",f"₹{f.cm.mean():,.2f}"),("Repeat rate",f"{rep:.1%}"),("On-time",f"{f.on_time.mean():.1%}")]
for c,(k,v) in zip(st.columns(6),m): c.metric(k,v)
st.caption("Repeat rate: customers with 2+ orders within the current filter. Margin excludes refunds (cost-sheet formula).")
def table(by):
    g=f.groupby(by)
    return pd.DataFrame({"orders":g.size(),"gmv":g.gmv.sum(),"aov":g.gmv.mean(),"margin_per_order":g.cm.mean(),"on_time_pct":g.on_time.mean()*100}).round(2)
a,b=st.columns(2)
a.subheader("Margin per order by hour band"); a.bar_chart(table("band").margin_per_order)
b.subheader("Orders by week"); b.line_chart(table("week").orders)
st.subheader("Drill-down: city → store → orders")
st.dataframe(table("city"),width="stretch")
city=st.selectbox("City",sorted(f.city.unique()))
st.dataframe(table(["city","store_id"]).loc[city],width="stretch")
store=st.selectbox("Store",sorted(f[f.city==city].store_id.unique()))
st.dataframe(f[f.store_id==store].sort_values("ts",ascending=False).head(500)[["order_id","ts","customer_id","gmv","discount","delivery_fee","refund","cm","on_time","grp"]],hide_index=True,width="stretch")
st.subheader("Experiment: free night delivery vs control")
st.dataframe(pd.read_csv("data/experiment.csv").round(4),hide_index=True)
st.subheader("Weekly lift in night orders per user (%)")
st.line_chart(pd.read_csv("data/novelty.csv").set_index("week")[["lift_pct","lo","hi"]])
st.subheader("Night orders forecast, next 4 weeks")
st.dataframe(pd.read_csv("data/forecast.csv").round(0),hide_index=True)
