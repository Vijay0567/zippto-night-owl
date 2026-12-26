from pathlib import Path
import json
import sys
import subprocess

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA, OUT = ROOT / "data", ROOT / "outputs"

st.set_page_config(page_title="Zippto Night Owl", page_icon="⚡",
                   layout="wide", initial_sidebar_state="expanded")

ORANGE, TEAL, BLUE = "#FF8A2A", "#19E0C0", "#3DA5FF"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;800&display=swap');
.stApp {background:#06142B;color:#fff;font-family:'Roboto',sans-serif;}
[data-testid="stHeader"] {background:transparent;}
.block-container {max-width:1550px;padding:2.2rem 1.5rem 1rem;}
[data-testid="stSidebar"] {background:#041024;border-right:1px solid #1C3457;}
[data-testid="stSidebar"] * {color:#DCE6F5;}
[data-testid="stSidebar"] button {justify-content:flex-start;border:0;background:transparent;padding:.65rem .9rem;}
[data-testid="stSidebar"] button > div {justify-content:flex-start;}
[data-testid="stSidebar"] button[kind="primary"] {background:#0D3A8C;}
.brand {font-size:1.7rem;font-weight:800;margin-bottom:18px;}
.brand span {color:#FF8A2A;}
.side-card {border:1px solid #1C3457;border-radius:10px;padding:14px;margin-top:40px;font-size:.82rem;line-height:1.6;}
.head {display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap;
       border-bottom:1px solid #1C3457;padding-bottom:12px;margin-bottom:8px;}
.title {font-size:2.6rem;font-weight:800;line-height:1.15;}
.sub {font-size:1.2rem;color:#C5D2E6;}
.meta {text-align:right;font-size:.85rem;font-weight:500;}
.meta b {color:#FFD166;}
.chip {display:inline-block;border:1px solid #31507C;border-radius:8px;padding:7px 14px;margin-top:10px;}
.kpis {display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:14px;margin-bottom:6px;}
.kpi {display:flex;align-items:center;gap:13px;background:#0A1F3D;border:1px solid #1C3457;border-radius:12px;padding:16px 12px;}
.icon {width:52px;height:52px;flex:none;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.5rem;}
.kpi small {display:block;font-size:.82rem;font-weight:500;}
.kpi strong {display:block;font-size:2rem;font-weight:800;line-height:1.25;}
[class*="st-key-panel"] {background:#0A1F3D;border-color:#1C3457!important;border-radius:12px;}
.ptitle {font-size:1.05rem;font-weight:700;}
table.svc {width:100%;border-collapse:collapse;font-size:.85rem;}
.svc th,.svc td {border:1px solid #1C3457;padding:7px 10px;text-align:left;}
.cols {display:flex;gap:14px;justify-content:space-between;align-items:center;min-height:118px;flex-wrap:wrap;}
.cols div {font-size:.78rem;color:#C5D2E6;}
.cols b {display:block;font-size:1.55rem;color:#fff;}
.cols b.lift {font-size:2.2rem;color:#2EE6A0;}
.banner {display:flex;justify-content:space-between;gap:30px;flex-wrap:wrap;background:#072A3A;
         border:1px solid #19B89E;border-radius:12px;padding:15px 22px;margin-top:8px;font-size:.9rem;}
.banner h4 {margin:0;padding:0;font-size:1.05rem;color:#2EE6C0;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_metrics():
    if not (DATA / "orders.csv").exists():
        subprocess.run([sys.executable, str(ROOT / "scripts" / "download_data.py")], check=True, cwd=ROOT)
    if not (OUT / "metrics.json").exists():
        subprocess.run([sys.executable, "-m", "src.analysis"], check=True, cwd=ROOT)
    return json.loads((OUT / "metrics.json").read_text(encoding="utf-8"))


try:
    m = load_metrics()
except Exception as e:
    st.error(f"Unable to load analysis outputs: {e}")
    st.info("Run `python scripts/download_data.py` and `python -m src.analysis`, then refresh.")
    st.stop()


def money(v):
    return f"{'-' if v < 0 else ''}₹{abs(v):,.2f}"


def inr(v):
    """Indian digit grouping: 2060800 -> ₹20,60,800"""
    s = f"{abs(v):.0f}"
    head, tail = s[:-3], s[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join(groups + [tail])


def kpis(items):
    cards = "".join(
        f'<div class="kpi"><div class="icon" style="background:{bg}">{icon}</div>'
        f'<div><small>{label}</small><strong style="color:{color}">{value}</strong></div></div>'
        for icon, bg, label, value, color in items)
    st.markdown(f'<div class="kpis">{cards}</div>', unsafe_allow_html=True)


def panel(key, title):
    box = st.container(border=True, key=f"panel_{key}")
    box.markdown(f'<div class="ptitle">{title}</div>', unsafe_allow_html=True)
    return box


def show(fig, key, height=250):
    fig.update_layout(template="plotly_dark", height=height, showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Roboto", color="#fff", size=13),
                      margin=dict(l=10, r=10, t=20, b=10))
    fig.update_xaxes(gridcolor="#1C3457")
    fig.update_yaxes(gridcolor="#1C3457")
    st.plotly_chart(fig, use_container_width=True, key=key, config={"displayModeBar": False})


def vbar(values, labels, colors, key):
    fig = go.Figure(go.Bar(x=["Night", "Day"], y=values, marker_color=colors, text=labels,
                           textposition="outside", cliponaxis=False, width=.6,
                           textfont=dict(size=17)))
    low, high = min(0, *values), max(0, *values)
    pad = (high - low) * .2
    fig.update_yaxes(range=[low - (pad if low < 0 else 0), high + pad])
    show(fig, key)


def hbar(df, col, labels, color, axis_title, key):
    fig = go.Figure(go.Bar(x=df[col], y=df["city"], orientation="h", marker_color=color,
                           text=labels, textposition="outside", cliponaxis=False))
    low, high = min(0, df[col].min()), max(0, df[col].max())
    pad = (high - low) * .25
    fig.update_xaxes(range=[low - (pad if low < 0 else 0), high + (pad if high > 0 else 0)],
                     title=axis_title)
    fig.update_yaxes(autorange="reversed")
    show(fig, key)


def overview_kpis():
    kpis([
        ("🛒", "#0D4FB5", "Clean delivered orders", f"{m['delivered_orders_all_weeks']:,}", "#fff"),
        ("🚀", "#0B6B60", "Orders since launch", f"{m['since_launch_delivered_orders']:,}", "#fff"),
        ("🌙", "#2B2F86", "Night order share", f"{m['night_order_share_pct']:.2f}%", "#fff"),
        ("📉", "#6E3038", "Night contribution / order", money(m["night_contribution_per_order_inr"]), ORANGE),
        ("☀️", "#1C6B3A", "Day contribution / order", money(m["day_contribution_per_order_inr"]), TEAL),
    ])


def unit_charts():
    a, b = st.columns(2)
    with a, panel("cm", "📊 Contribution margin per order"):
        v = [m["night_contribution_per_order_inr"], m["day_contribution_per_order_inr"]]
        vbar(v, [money(x) for x in v], [ORANGE, TEAL], "cm")
    with b, panel("aov", "📊 Average order value"):
        v = [m["night_aov_inr"], m["day_aov_inr"]]
        vbar(v, [money(x) for x in v], [ORANGE, TEAL], "aov")


def city_charts():
    a, b = st.columns(2)
    with a, panel("gmv", "📍 Net GMV by city since launch"):
        d = pd.DataFrame(m["city_net_gmv"]).sort_values("net_gmv", ascending=False)
        d["lakh"] = d["net_gmv"] / 100000
        hbar(d, "lakh", [f"₹{x:.2f} lakh" for x in d["lakh"]], BLUE, "Net GMV (₹ Lakh)", "gmv")
    with b, panel("citycm", "🏙️ City-level night contribution"):
        d = pd.DataFrame(m["city_night_contribution"]).sort_values("city")
        col = "contribution_per_night_order"
        hbar(d, col, [money(x) for x in d[col]], [ORANGE if x < 0 else TEAL for x in d[col]],
             "Contribution per Night Order (₹)", "citycm")


def service_panel():
    with panel("svc", "🛡️ Service quality & customer behaviour"):
        rows = [
            ("On-time delivery", f"{m['night_on_time_pct']:.2f}%", f"{m['day_on_time_pct']:.2f}%"),
            ("Refund rate", f"{m['night_refund_rate_pct']:.2f}%", f"{m['day_refund_rate_pct']:.2f}%"),
            ("Night repeat rate", f"{m['night_repeat_rate_pct']:.2f}%", "-"),
        ]
        body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
        st.markdown(f'<table class="svc"><tr><th>Metric</th><th>Night</th><th>Day</th></tr>{body}</table>',
                    unsafe_allow_html=True)


def experiment_panel():
    with panel("exp", "🧪 Free-delivery experiment"):
        groups = "".join(
            f'<div>{str(r["experiment_group"]).replace("_", " ").title()}'
            f'<b>{r["night_orders_per_assigned_user"]:.4f}</b>night orders/user</div>'
            for r in m["experiment"])
        st.markdown(
            f'<div class="cols"><div><b class="lift">{m["experiment_lift_pct"]:+.2f}%</b>'
            f'Lift in night orders per user</div>{groups}</div>', unsafe_allow_html=True)


def quality_panel():
    with panel("dq", "🗄️ Data quality highlights"):
        st.markdown(
            f'<div class="cols">'
            f'<div><b>{m["duplicate_order_rows_removed"]:,}</b>Duplicate<br>rows removed</div>'
            f'<div><b>{m["raw_utc_timestamp_rows"]:,}</b>UTC-stamped<br>rows</div>'
            f'<div><b>{inr(m["total_night_store_cost_inr"])}</b>Total night<br>store cost</div></div>',
            unsafe_allow_html=True)


def insight_banner():
    cm = m["night_contribution_per_order_inr"]
    result = "run at a loss" if cm < 0 else "make a profit"
    st.markdown(
        f'<div class="banner"><div><h4>💡 Key insight</h4>Night orders are '
        f'{m["night_order_share_pct"]:.2f}% of orders with a {m["night_repeat_rate_pct"]:.2f}% repeat rate, '
        f'but {result} ({money(abs(cm))} per order).<br>'
        f'Optimise rider and store costs before scaling night delivery further.</div>'
        f'<div><h4>✅ CFO recommendation</h4>Improve unit economics, then expand.</div></div>',
        unsafe_allow_html=True)


# Sidebar navigation
PAGES = {
    "Overview": ":material/home:",
    "City Analysis": ":material/location_on:",
    "Night Orders": ":material/dark_mode:",
    "Customers": ":material/group:",
    "Experiment": ":material/science:",
    "Data Quality": ":material/database:",
    "About": ":material/info:",
}
st.session_state.setdefault("page", "Overview")


def go_to(name):
    st.session_state.page = name


with st.sidebar:
    st.markdown('<div class="brand"><span>⚡</span> Zippto</div>', unsafe_allow_html=True)
    for name, icon in PAGES.items():
        st.button(name, icon=icon, key=f"nav_{name}", on_click=go_to, args=(name,),
                  type="primary" if st.session_state.page == name else "secondary",
                  use_container_width=True)
    st.markdown('<div class="side-card"><b>India AI Open<br>Round 2</b><br>Data Analyst (Gen AI) · Build</div>',
                unsafe_allow_html=True)
page = st.session_state.page

st.markdown(
    f'<div class="head"><div><div class="title">Zippto Night Owl</div>'
    f'<div class="sub">Are late-night orders making or losing money?</div></div>'
    f'<div class="meta">INDIA AI OPEN · ROUND 2 · 16-WEEK ANALYSIS · <b>IST</b><br>'
    f'<span class="chip">📅 {m["launch_start_ist"]} – {m["launch_end_ist"]}</span></div></div>',
    unsafe_allow_html=True)

if page == "Overview":
    overview_kpis()
    unit_charts()
    city_charts()
    a, b, c = st.columns([1, 1.15, .95])
    with a:
        service_panel()
    with b:
        experiment_panel()
    with c:
        quality_panel()
    insight_banner()
elif page == "City Analysis":
    city_charts()
    d = pd.DataFrame(m["city_net_gmv"]).sort_values("net_gmv", ascending=False)
    d = d[["city", "gmv", "refunds", "net_gmv"]]
    d.columns = ["City", "Delivered GMV (₹)", "Refunds (₹)", "Net GMV (₹)"]
    st.dataframe(d.style.format({c: "₹{:,.2f}" for c in d.columns[1:]}),
                 use_container_width=True, hide_index=True)
    st.info(f"Most negative night contribution per order: {m['most_negative_night_cm_city']}")
elif page == "Night Orders":
    overview_kpis()
    unit_charts()
elif page == "Customers":
    service_panel()
    kpis([("🔁", "#0B6B60", "Night repeat customers (2+)", f"{m['night_repeat_customers_2plus']:,}", TEAL)])
elif page == "Experiment":
    experiment_panel()
    st.dataframe(pd.DataFrame(m["experiment"]), use_container_width=True, hide_index=True)
    st.caption("Check statistical significance and contribution economics before scaling the offer.")
elif page == "Data Quality":
    quality_panel()
    st.markdown(f"""
**Store-nights charged:** {m['night_enabled_stores'] * m['night_store_nights']:,} (includes no-order nights)

- Naive timestamps are read as IST; timestamps ending in `Z` are converted from UTC to IST.
- Duplicate `order_id` rows are removed, preferring the app row over the legacy row.
- City aliases and whitespace are normalised using the store master.
- Test and non-delivered orders are excluded.
- Refunds reduce net GMV and goods revenue.
- Night means 00:00–03:59 IST. Launch begins 28 September 2026.
""")
else:
    st.markdown("""
**Zippto Night Owl** shows the economics of late-night delivery over a 16-week window.

Analysis: `src/analysis.py` · SQL: `sql/analysis.sql` · CFO memo: `reports/cfo_report.pdf`
""")
