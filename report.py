import pandas as pd
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from run import db
S=getSampleStyleSheet(); story=[]
H=lambda t:story.append(Paragraph(t,S['Heading2'])); P=lambda t:story.append(Paragraph(t,S['BodyText']))
def T(rows,w=None):
    t=Table([[Paragraph('0.0' if str(c)=='-0.0' else str(c),S['BodyText']) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP')])); story.append(t)
H('CFO memo: Night Owl')
P('<b>Decision:</b> Night delivery loses money today. End free night delivery now. Keep nights in Bengaluru and Mumbai on a 6-week test with the Rs 25 fee; pause night operations in Gurugram and Hyderabad.')
P('<b>Evidence 1.</b> Contribution margin per order since launch: night Rs -21.52, day Rs 97.17 (about Rs 6.3 lakh lost on nights in 8 weeks). Nights earn Rs 48.71 before store cost, so volume does not cover the Rs 2,300 per store-night: about 33 orders per store-night against about 47 needed.')
P('<b>Evidence 2.</b> Loss is concentrated: per night order Hyderabad Rs -52.14, Gurugram Rs -50.65, Mumbai Rs -9.41, Bengaluru Rs -1.77.')
P('<b>Evidence 3.</b> Free delivery raised night orders per user 14.9%, but the weekly lift fell from 36.6% to about 0% by week 8, and total margin per user before store cost fell Rs 7.47 (95% CI Rs 1.16 to 13.77). No significant gain in conversion or day orders, so no evidence of a new habit.')
P('<b>Why keep two cities:</b> a rough estimate (not tested) with every user paying the fee, at the control group order rate, gives night margin per order of about Rs +8 in Bengaluru, -1 in Mumbai, -43 in Hyderabad and -46 in Gurugram. Mumbai is break-even at best, so it stays on test only.')
P('<b>Risks.</b> (1) Only 8 weeks of data; habits may take longer. (2) The fee was never tested against closing nights, and city-level actions were not experimentally tested; Bengaluru and Mumbai may stay slightly negative. (3) Closing nights may hurt retention or brand. (4) Store cost of Rs 2,300 is taken as fully avoidable if nights close. (5) Deducting refunds would worsen night margin.')
P('<b>Review after 6 weeks:</b> keep a city only if night margin per order is at or above zero.')
story.append(PageBreak())
H('M1 Data quality'); T([['Issue','Rows affected','Fix'],
['Duplicate order rows (same order from two systems)','3,702','Keep one per order_id; copies agree after city and time fixes'],
['City spellings (13 variants)','102,359 raw rows','Mapped to 4 cities'],
['UTC timestamps (legacy_pos)','102,224 raw rows','+5:30 to IST before any date or night filter'],
['Test orders (C_TEST_QA, Rs 1)','917 raw; 900 after dedup','Removed'],
['Refunds as negative rows','10,005','Netted against original order, not counted as orders'],
['Cancelled orders','8,661','Excluded']],[200,100,160])
story.append(Spacer(1,6)); P('Counts: 340,249 raw, 336,547 after dedup, 335,647 after test removal, 316,981 delivered.')
H('M2 Unit economics (since launch)'); P('CM = 22% x (GMV - discount) + delivery fee - rider - Rs 7 packaging - night store cost. Refunds are not deducted (cost-sheet formula). If deducted, night CM is Rs -24.36 (margin share) or Rs -34.44 (full refund value). Night orders are not margin-positive.')
ov=db.sql("""SELECT CASE WHEN night THEN 'Night (00-04)' ELSE 'Day' END AS type, count(*) orders, avg(gmv) gmv, -avg(discount) discount, avg(delivery_fee) fee, avg(net_rev) net_rev,
 -avg(rider) rider, -avg(pack) pack, -(CASE WHEN night THEN (SELECT sum(cost) FROM store_night)/count(*) ELSE 0 END) store,
 avg(net_rev-rider-pack)-(CASE WHEN night THEN (SELECT sum(cost) FROM store_night)/count(*) ELSE 0 END) cm FROM o WHERE post GROUP BY night ORDER BY night DESC""").df().round(1)
P('<b>Overall build-up per order (Rs):</b> net revenue = 22% x (GMV - discount) + delivery fee. Night store cost is Rs 2.06M (16 stores x 56 nights x Rs 2,300) spread over night orders.')
ov[ov.select_dtypes('number').columns]+=0.0
T([list(ov.columns)]+ov.values.tolist())
story.append(Spacer(1,6)); P('<b>By hour band and city (Rs per order):</b>')
h=pd.read_csv('data/unit_economics.csv',dtype={'band':str,'city':str}).round(1); h['disc']=-h.disc; h['rider']=-h.rider; h['pack']=-h.pack; h['store']=-h.store; h[h.select_dtypes('number').columns]+=0.0
T([['Band','City','Orders','GMV','Disc.','Fee','Net rev','Rider','Pack','Store','CM']]+h[['band','city','orders','gmv','disc','fee','net_rev','rider','pack','store','cm']].values.tolist())
H('M4 Experiment')
P('Unit: assigned user (42,000), including users with no orders. Split 21,098 / 20,902, sample-ratio p = 0.34. Pre-period orders (p = 0.83), pre-period GMV (p = 0.53) and city mix (p = 0.49) are balanced. Signup date differs (p = 0.021); this is one of several checks, and it is a caveat.')
e=pd.read_csv('data/experiment.csv'); pv=e.p.map(lambda v:'&lt;0.001' if v<0.001 else f'{v:.3f}'); e=e.round(3); e['p']=pv; e['lift_pct']=e.lift_pct.round(1); T([['Metric','Control','Free','Diff','CI low','CI high','Lift %','p']]+e.values.tolist(),[137,58,58,58,58,58,44,44])
P('95% intervals; ratio metrics use the delta method with the user as unit.')
H('Novelty check'); n=pd.read_csv('data/novelty.csv').round(3); T([['Week','Control','Free','Lift %','CI low','CI high']]+n.values.tolist()); P('Lift falls about 4.3 points per week (p = 0.002, 8 points).')
H('Bonus'); P('Day-order habit: in control, night adopters went from 0.432 to 0.427 day orders per week, others from 0.425 to 0.428. No sign of extra day ordering (observational).')
P('4-week forecast (linear trend on last 6 weeks, 95% prediction interval):'); f=pd.read_csv('data/forecast.csv').round(0); T([['Week','Forecast','Low','High']]+f.values.tolist())
H('M7 AI judgment')
P('AI (Claude) wrote the cleaning SQL, analysis, dashboard and this draft. Checks run: row counts reconcile from raw to delivered; duplicate copies agree on time and city after fixes; every refund matches a delivered order; no night orders at non-night stores. Checked by me (the analyst): on the live dashboard I filtered City = Mumbai and Hour band = 00-02 and got 6,513 orders, margin Rs -9.25 per order and 81.5% on-time, matching the Mumbai 00-02 row (-9.3). Where AI was wrong: its first SQL used "week" as a bare column alias, DuckDB rejected it, and it was fixed with AS. Its first dashboard also crashed because it treated a date column as datetime; a headless app test caught it. A second crash came from decimal cost columns, fixed by casting to DOUBLE.')
H('M3 The 12 questions')
QS=['Delivered orders after cleaning', 'Net GMV by city since launch (Rs)', 'Night share of orders (%)', 'AOV (Rs): day / night', 'On-time %: day / night', 'CM per order (Rs): day / night', 'City with worst night CM per order', 'Night repeat rate (%)', 'Refund rate %: day / night', 'Duplicate rows removed', 'Raw rows with UTC timestamps', 'Night orders per user: control / free, lift']
rows=[['#','Question','Answer']]
for i,b in enumerate(open('sql/02_questions.sql').read().split('-- Q')[1:]):
    n_,sql=b.split('\n',1); d=db.sql(sql.strip().rstrip(';')).df()
    if i==1: a_='; '.join(f'{x.city} {x.net_gmv:,.0f}' for x in d.itertuples())+' (ranked)'
    elif i==6: a_=f'{d.city[0]} ({d.cm_per_night_order[0]}); then '+', '.join(f'{x.city} {x.cm_per_night_order}' for x in d.iloc[1:].itertuples())
    elif len(d)==2 and 'night' in d.columns: a_=f'day {d.iloc[0,1]} / night {d.iloc[1,1]}'
    elif i==11: a_=f'control {d.control[0]} / free {d.free[0]}, lift {d.lift_pct[0]}%'
    else: a_=str(d.iloc[0,0])
    rows.append([n_.strip(),QS[i],a_])
T(rows,[25,215,260])
for b in open('sql/02_questions.sql').read().split('-- Q')[1:]:
    n_,sql=b.split('\n',1); ans=db.sql(sql.strip().rstrip(';')).df()
    k=len(story); story.append(Paragraph('Q'+n_,S['Heading3'])); T([list(ans.columns)]+ans.astype(str).values.tolist()); story.append(Preformatted(sql.strip(),S['Code'],maxLineLength=85)); story[k:]=[KeepTogether(story[k:])]
P('Queries run on the views built in sql/01_clean.sql.')
SimpleDocTemplate('REPORT.pdf',leftMargin=40,rightMargin=40).build(story)
