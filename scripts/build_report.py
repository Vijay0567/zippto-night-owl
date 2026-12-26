from pathlib import Path
import json
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether

ROOT=Path(__file__).resolve().parents[1]
M=json.loads((ROOT/'outputs'/'metrics.json').read_text())
OUT=ROOT/'reports'/'cfo_report.pdf'
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='Small', parent=styles['BodyText'], fontSize=8, leading=10))
styles.add(ParagraphStyle(name='Sub', parent=styles['Heading2'], textColor=colors.HexColor('#17365D'), spaceBefore=8, spaceAfter=5))
styles.add(ParagraphStyle(name='Title2', parent=styles['Title'], textColor=colors.HexColor('#10243A'), fontSize=22, leading=26))
story=[]
story += [Paragraph('ZIPPTO NIGHT OWL', styles['Title2']), Paragraph('Are late-night orders making or losing money?', styles['Heading2']), Paragraph('India AI Open · Round 2 · Data Analyst (Gen AI)', styles['BodyText']), Spacer(1,5*mm)]
story += [Paragraph('<b>Executive conclusion</b>',styles['Sub']), Paragraph(f"Night delivery is generating repeat demand, but it is currently contribution-negative. Night orders represent <b>{M['night_order_share_pct']:.2f}%</b> of delivered orders since launch and have a <b>{M['night_repeat_rate_pct']:.2f}%</b> repeat rate. Yet contribution is <b>₹{M['night_contribution_per_order_inr']:,.2f} per night order</b>, compared with <b>₹{M['day_contribution_per_order_inr']:,.2f}</b> during the day. The free-delivery cohort placed {M['experiment_lift_pct']:.2f}% more night orders per assigned user than control.",styles['BodyText']),Spacer(1,3*mm)]
summary=[['Metric','Result'],['Clean delivered orders (all weeks)',f"{M['delivered_orders_all_weeks']:,}"],['Delivered orders since launch',f"{M['since_launch_delivered_orders']:,}"],['Night / day orders',f"{M['since_launch_night_orders']:,} / {M['since_launch_day_orders']:,}"],['Night store fixed cost',f"₹{M['total_night_store_cost_inr']:,.0f}"],['Analysis period',f"28 Sep–22 Nov 2026 ({M['night_store_nights']} nights)"]]
t=Table(summary,colWidths=[80*mm,85*mm]); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#B7C9D6')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F2F6FA')]),('PADDING',(0,0),(-1,-1),6)])); story += [t,Spacer(1,4*mm)]

story += [Paragraph('1. Answers to the 12 business questions',styles['Sub'])]
answers=[
('1','Clean delivered orders, all 16 weeks',f"{M['delivered_orders_all_weeks']:,}",'COUNT(*) on deduplicated, non-test DELIVERED orders.'),
('2','Net GMV by city since launch','Ranked below','SUM(GMV + linked negative refund GMV), grouped by canonical city.'),
('3','Night share since launch',f"{M['night_order_share_pct']:.2f}%",f"{M['since_launch_night_orders']:,} night orders / {M['since_launch_delivered_orders']:,} delivered orders."),
('4','Average order value',f"Night ₹{M['night_aov_inr']:,.2f}; Day ₹{M['day_aov_inr']:,.2f}",'AVG(original delivered-order GMV), grouped by night flag.'),
('5','On-time delivery',f"Night {M['night_on_time_pct']:.2f}%; Day {M['day_on_time_pct']:.2f}%",'Delivered minutes <= promised minutes, divided by delivered orders.'),
('6','Contribution margin per order',f"Night ₹{M['night_contribution_per_order_inr']:,.2f}; Day ₹{M['day_contribution_per_order_inr']:,.2f}",'Net revenue less rider and packaging cost; full night store fixed cost deducted from night contribution.'),
('7','Most negative city night contribution',f"{M['most_negative_night_cm_city']} (₹{min(x['contribution_per_night_order'] for x in M['city_night_contribution']):,.2f}/night order)",'City variable contribution less its four stores × ₹2,300 × 56 nights, divided by night orders.'),
('8','Night repeat rate',f"{M['night_repeat_rate_pct']:.2f}%",f"{M['night_repeat_customers_2plus']:,} of {M['night_repeat_customers']:,} customers with at least one night order placed 2+."),
('9','Refund rate',f"Night {M['night_refund_rate_pct']:.2f}%; Day {M['day_refund_rate_pct']:.2f}%",'Absolute linked refunded GMV / delivered GMV, grouped by original order night flag.'),
('10','Duplicate order rows removed',f"{M['duplicate_order_rows_removed']:,}",'Raw row count minus distinct raw order_id count.'),
('11','Raw rows stamped UTC',f"{M['raw_utc_timestamp_rows']:,}","Count of raw created_at values ending in 'Z'."),
('12','Experiment night orders per assigned user',f"Free {next(x['night_orders_per_assigned_user'] for x in M['experiment'] if x['experiment_group']=='free_delivery'):.4f}; Control {next(x['night_orders_per_assigned_user'] for x in M['experiment'] if x['experiment_group']=='control'):.4f}; Lift +{M['experiment_lift_pct']:.2f}%",'Night orders per unique assigned user; includes assigned users with zero night orders.'),
]
rows=[['Q','Business question','Answer','Query / calculation']]
for a in answers: rows.append([a[0],Paragraph(a[1],styles['Small']),Paragraph(a[2],styles['Small']),Paragraph(a[3],styles['Small'])])
t=Table(rows,colWidths=[9*mm,43*mm,43*mm,70*mm],repeatRows=1)
t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#B7C9D6')),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F5F8FB')]),('PADDING',(0,0),(-1,-1),4)])); story += [t,Spacer(1,4*mm)]

story += [Paragraph('2. City rankings',styles['Sub'])]
city_rows=[['Rank','City','Delivered GMV','Refund GMV','Net GMV']]
for i,x in enumerate(M['city_net_gmv'],1): city_rows.append([str(i),x['city'],f"₹{x['gmv']:,.2f}",f"₹{x['refunds']:,.2f}",f"₹{x['net_gmv']:,.2f}"])
t=Table(city_rows,colWidths=[13*mm,35*mm,42*mm,42*mm,42*mm]); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#B7C9D6')),('PADDING',(0,0),(-1,-1),5),('ALIGN',(2,1),(-1,-1),'RIGHT')])); story += [t,Spacer(1,3*mm)]
city_rows=[['City','Night orders','Fixed cost allocated','Contribution / night order']]
for x in sorted(M['city_night_contribution'],key=lambda x:x['contribution_per_night_order']): city_rows.append([x['city'],f"{x['night_orders']:,}",f"₹{x['night_store_cost']:,.0f}",f"₹{x['contribution_per_night_order']:,.2f}"])
t=Table(city_rows,colWidths=[42*mm,30*mm,45*mm,55*mm]); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#B7C9D6')),('PADDING',(0,0),(-1,-1),5)])); story += [t,Spacer(1,3*mm)]

story += [Paragraph('3. CFO memo and recommendations',styles['Sub']),Paragraph('Night delivery shows promising customer behaviour but destroys contribution under the current footprint. The service should not be scaled until order density and operating costs improve.',styles['BodyText'])]
for item in [
'<b>Hold footprint expansion.</b> Maintain the current service while testing economics improvements.',
'<b>Prioritize Hyderabad and Gurugram.</b> Their night contribution is the weakest at −₹284.06 and −₹280.38 per order respectively.',
'<b>Increase orders per store-night.</b> Test fewer night-enabled stores, shared hubs, tighter delivery radii and minimum basket thresholds.',
'<b>Target incentives.</b> The free-delivery group placed 13.81% more night orders per assigned user, but measure incremental contribution after subsidy and validate statistical significance.',
'<b>Protect service quality.</b> Night on-time performance is stronger than day performance in this dataset; avoid cost cuts that damage this advantage.'
]: story.append(Paragraph('• '+item,styles['BodyText']))

story += [Paragraph('4. Methodology and caveats',styles['Sub']),Paragraph('Naive timestamps are treated as IST; trailing Z timestamps are converted from UTC by +05:30. Duplicate order IDs are deduplicated, preferring app rows when available. City aliases are trimmed and normalized, then store master data is used for canonical city. Test and non-delivered orders are excluded from delivered-order metrics. Refund rows ending in -R are linked to the base order ID. Refund GMV reduces net GMV and reverses the 22% goods-margin component in contribution; the delivery fee remains as recorded because refund rows do not carry a fee reversal.',styles['Small']),Spacer(1,2*mm),Paragraph(f"The launch period covers {M['night_store_nights']} calendar nights from 28 September through 22 November 2026. There are {M['night_enabled_stores']} night-enabled stores, so total fixed cost is {M['night_enabled_stores']} × ₹2,300 × {M['night_store_nights']} = ₹{M['total_night_store_cost_inr']:,.0f}. This includes zero-order store-nights. The experiment metric is descriptive orders per assigned user, not a statistical significance test or direct profit lift.",styles['Small'])]

def footer(canvas,doc):
    canvas.saveState(); canvas.setFont('Helvetica',8); canvas.setFillColor(colors.HexColor('#65758B'))
    canvas.drawString(18*mm,10*mm,'Zippto Night Owl · India AI Open Round 2')
    canvas.drawRightString(192*mm,10*mm,f'Page {doc.page}')
    canvas.restoreState()

doc=SimpleDocTemplate(str(OUT),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=18*mm,title='Zippto Night Owl CFO Report',author='Data Analysis Project')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
