# Zippto Night Owl: Are Late-Night Orders Making or Losing Money?

**India AI Open · Round 2 · Data Analyst (Gen AI)**

An end-to-end, reproducible analysis of Zippto's 16-week order dataset. The project cleans mixed IST/UTC timestamps, removes duplicate order IDs, normalizes city names, links refunds to delivered orders, answers all 12 business questions, and presents the CFO findings in a Streamlit dashboard.

## Stack

- Python + Pandas for ETL and analysis
- SQLite SQL query pack for reproducible business questions
- Streamlit + Plotly for the interactive dashboard
- ReportLab for the CFO report PDF

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_data.py
python -m src.analysis
streamlit run dashboard/app.py
```

The data downloader fetches the supplied public challenge ZIP and extracts the original source files into `data/`. The raw orders file is intentionally not committed to Git by default; the pipeline recreates `outputs/` locally.

## Project structure

```text
src/analysis.py             Cleaning, metrics and output generation
sql/analysis.sql            SQL equivalents for the 12 questions
dashboard/app.py            Interactive CFO dashboard
scripts/download_data.py    Downloads and extracts challenge data
reports/cfo_report.pdf      Final CFO memo and analysis
outputs/metrics.json        Calculated results
outputs/city_net_gmv.csv    City ranking
outputs/city_night_contribution.csv
outputs/experiment_results.csv
```

## Data rules implemented

1. Naive timestamps are treated as IST. A timestamp ending in `Z` is UTC and is converted to IST (+05:30).
2. Duplicate `order_id` rows are removed. Where both sources exist, the `app` row is preferred because its timestamp is already in IST; otherwise the available row is retained.
3. City aliases and whitespace are normalized, then the store dimension is used as the canonical city source.
4. Test orders are excluded. The delivered-order fact table contains `DELIVERED` rows only.
5. Refund rows ending in `-R` are linked to the original delivered `order_id`. Their negative GMV reduces net GMV and goods revenue.
6. Night is local IST hour 00:00–03:59. Launch begins 28 September 2026, 00:00 IST.
7. Contribution uses `22% × (GMV − discount + refund GMV) + delivery fee − rider cost − packaging`. Night store costs are then deducted across every night-enabled store for every calendar night in the launch period, including zero-order store-nights.

## Important interpretation

The cost sheet defines net revenue as 22% of post-discount goods value plus delivery fee. Refund rows carry negative GMV but no separate fee reversal, so the analysis reverses the goods-margin component for refunded GMV and leaves the delivery fee as recorded. Night store costs are allocated in full to night orders, not diluted across day orders.

## Deployment

Deploy `dashboard/app.py` to Streamlit Community Cloud. Set the repository root as the app root and `dashboard/app.py` as the main file. The app downloads the public dataset and runs the same analysis pipeline if outputs are not present.

## Validation

Run `python -m src.analysis` and compare `outputs/metrics.json` with the report. All answers are generated from the same cleaning pipeline, not manually typed into the dashboard.
