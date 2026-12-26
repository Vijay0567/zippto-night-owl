# Zippto Night Owl 🌙
### Are Late-Night Orders Making or Losing Money?

**India AI Open | Round 2 | Data Analyst (Gen AI)**

An end-to-end business analytics project investigating whether Zippto's late-night food delivery operations are financially sustainable.

The project analyzes 16 weeks of order data, covering data cleaning, revenue analysis, customer behavior, delivery performance, city-level economics, and contribution margin. The findings are presented through an interactive Streamlit dashboard and a CFO report.

## 📊 Key Business Findings

| Metric | Result |
|---|---:|
| Delivered orders (all weeks) | 316,981 |
| Delivered orders since launch | 51,866 |
| Late-night order share | 16.91% |
| Night average order value | ₹474.36 |
| Day average order value | ₹575.10 |
| Night contribution per order | -₹189.05 |
| Day contribution per order | ₹94.65 |
| Night on-time delivery rate | 79.67% |
| Day on-time delivery rate | 67.00% |

**Key takeaway:** Late-night orders have a negative contribution per order after allocating night store costs, while daytime orders remain profitable under the project's cost methodology.

## 🛠️ Technology Stack

- **Python & Pandas:** Data cleaning, transformation and analysis.
- **SQLite & SQL:** Reproducible business queries.
- **Streamlit:** Interactive business dashboard.
- **Plotly:** Data visualization.
- **ReportLab:** Automated CFO report generation.

## 📁 Project Structure

```text
zippto-night-owl/
│
├── dashboard/
│   └── app.py
│
├── data/
│   ├── orders.csv
│   ├── customers.csv
│   ├── stores.csv
│   ├── riders.csv
│   ├── cost_sheet.json
│   ├── cost_rider_by_hour.csv
│   ├── experiment_assignment.csv
│   └── questions.md
│
├── outputs/
│   ├── metrics.json
│   ├── answer_table.csv
│   ├── city_net_gmv.csv
│   ├── city_night_contribution.csv
│   └── experiment_results.csv
│
├── reports/
│   ├── answers_and_queries.md
│   ├── cfo_memo.md
│   └── cfo_report.pdf
│
├── scripts/
│   ├── download_data.py
│   └── build_report.py
│
├── sql/
│   └── analysis.sql
│
├── src/
│   └── analysis.py
│
├── requirements.txt
└── README.md
```

## ⚙️ Run the Project Locally

### 1. Clone the repository

```bash
git clone https://github.com/Vijay0567/zippto-night-owl.git
cd zippto-night-owl
```

### 2. Create and activate a virtual environment

**Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the analysis

```bash
python -m src.analysis
```

### 5. Launch the dashboard

```bash
streamlit run dashboard/app.py
```

The repository includes the source datasets and generated analysis outputs. The analysis script can regenerate the outputs using the same cleaning and calculation logic.

## 🧹 Data Cleaning & Business Rules

The project follows consistent data-processing rules:

1. **Timestamp standardization:** Naive timestamps are treated as IST. UTC timestamps ending in `Z` are converted to IST.
2. **Duplicate handling:** Duplicate `order_id` records are removed, preferring the app record where both sources exist.
3. **City normalization:** City aliases and inconsistent spellings are standardized using the store dimension.
4. **Order filtering:** Test orders are excluded, and delivered-order analysis uses delivered orders only.
5. **Refund handling:** Refund records are linked to their original delivered orders. Negative GMV is included when calculating net GMV.
6. **Night segmentation:** Night orders are those placed between 00:00 and 03:59 IST.
7. **Launch period:** The night delivery launch period begins on 28 September 2026 at 00:00 IST.

## 💰 Contribution Margin Methodology

Contribution is calculated using:

```text
Contribution =
22% × (GMV - Discount + Refund GMV)
+ Delivery Fee
- Rider Cost
- Packaging Cost
```

Night store operating costs are subsequently allocated across every night-enabled store for each calendar night in the launch period, including store-nights with zero orders.

This approach helps evaluate the actual economics of operating the late-night service rather than looking at order revenue alone.

## 📈 Business Questions & Analysis

The project answers all 12 business questions, covering:

- Delivered order volume and data quality.
- Net GMV by city.
- Night order share after launch.
- Night versus day average order value.
- On-time delivery performance.
- Refund rates and customer repeat behavior.
- City-level night contribution.
- Night operating costs.
- Free-delivery experiment performance.

The detailed answers and corresponding SQL queries are available in `reports/answers_and_queries.md`.

## 🚀 Deployment

The Streamlit dashboard can be deployed using **Streamlit Community Cloud**.

- Repository: `Vijay0567/zippto-night-owl`
- Main file: `dashboard/app.py`
- Dependencies: `requirements.txt`

## ✅ Validation & Reproducibility

Run the following command to regenerate the analysis:

```bash
python -m src.analysis
```

The calculated results are saved under `outputs/metrics.json` and the related CSV files.

The dashboard and CFO report use the same underlying analysis pipeline to maintain consistency across the project.

---
Live Link:  https://vijayzippto-night-owl.streamlit.app/

**Project:** Zippto Night Owl  
**Track:** Data Analyst (Gen AI)  
**Competition:** India AI Open | Round 2
