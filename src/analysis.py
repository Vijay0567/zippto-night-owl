"""Reproducible cleaning and analysis for Zippto Night Owl (India AI Open Round 2)."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
LAUNCH = pd.Timestamp("2026-09-28 00:00:00")

CITY_ALIASES = {
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}


def load_and_clean() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(DATA / "orders.csv")
    raw_rows = len(raw)
    utc_mask = raw["created_at"].astype(str).str.endswith("Z")
    utc_rows = int(utc_mask.sum())

    # Naive timestamps are already IST. A trailing Z explicitly means UTC.
    parsed = pd.to_datetime(raw["created_at"].astype(str).str.replace("Z", "", regex=False), errors="coerce")
    parsed.loc[utc_mask] = parsed.loc[utc_mask] + pd.Timedelta(hours=5, minutes=30)
    raw["created_ist"] = parsed

    # Duplicate IDs exist across app and legacy_pos. Prefer app's native IST row.
    raw["_source_priority"] = raw["source_system"].map({"app": 0, "legacy_pos": 1}).fillna(2)
    duplicate_rows_removed = int(raw["order_id"].duplicated(keep="first").sum())
    clean = (raw.sort_values(["_source_priority"], kind="stable")
                 .drop_duplicates("order_id", keep="first")
                 .drop(columns="_source_priority"))

    # Strip whitespace and normalize known city aliases; use store dimension as a final canonical check.
    clean["city"] = clean["city"].astype(str).str.strip()
    clean["city"] = clean["city"].map(lambda x: CITY_ALIASES.get(x.lower(), x))
    stores = pd.read_csv(DATA / "stores.csv")
    store_city = stores.set_index("store_id")["city"].to_dict()
    clean["city"] = clean["store_id"].map(store_city).fillna(clean["city"])

    # Refunds are separate negative rows. Link their -R IDs back to the delivered order.
    refunds = clean[(clean["status"] == "REFUNDED") & (~clean["is_test"].astype(bool))].copy()
    refunds["base_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
    refund_by_order = refunds.groupby("base_order_id")["gmv"].sum()

    delivered = clean[(clean["status"] == "DELIVERED") & (~clean["is_test"].astype(bool))].copy()
    delivered["refund_gmv"] = delivered["order_id"].map(refund_by_order).fillna(0.0)
    delivered["net_gmv"] = delivered["gmv"] + delivered["refund_gmv"]
    delivered["hour"] = delivered["created_ist"].dt.hour
    delivered["night"] = delivered["hour"].between(0, 3)
    delivered["since_launch"] = delivered["created_ist"] >= LAUNCH

    rider_cost = pd.read_csv(DATA / "cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
    costs = json.loads((DATA / "cost_sheet.json").read_text())
    delivered["rider_cost"] = delivered["hour"].map(rider_cost)
    delivered["packaging_cost"] = float(costs["packaging_cost_per_order"])
    # Refund GMV reduces goods revenue at the stated gross margin; refund rows do not carry a fee reversal.
    delivered["net_revenue"] = (
        float(costs["gross_margin_on_goods"]) *
        (delivered["gmv"] - delivered["discount"] + delivered["refund_gmv"])
        + delivered["delivery_fee"]
    )
    delivered["variable_contribution"] = (
        delivered["net_revenue"] - delivered["rider_cost"] - delivered["packaging_cost"]
    )

    meta = {
        "raw_order_rows": raw_rows,
        "raw_utc_timestamp_rows": utc_rows,
        "duplicate_order_rows_removed": duplicate_rows_removed,
        "unique_order_rows_after_dedup": int(len(clean)),
        "delivered_orders_all_weeks": int(len(delivered)),
        "test_delivered_rows_excluded_after_dedup": int(((clean.status == "DELIVERED") & clean.is_test.astype(bool)).sum()),
        "launch_start_ist": str(LAUNCH),
        "launch_end_ist": str(delivered.loc[delivered.since_launch, "created_ist"].max()),
    }
    return delivered, meta


def calculate_metrics(delivered: pd.DataFrame, meta: dict) -> dict:
    launch = delivered[delivered["since_launch"]].copy()
    night = launch[launch["night"]]
    day = launch[~launch["night"]]
    stores = pd.read_csv(DATA / "stores.csv")
    stores["night_enabled"] = stores["night_enabled"].astype(str).str.lower().eq("true")
    night_stores_by_city = stores[stores.night_enabled].groupby("city").size()
    first_night = LAUNCH.normalize()
    last_night = launch["created_ist"].max().normalize()
    night_count = len(pd.date_range(first_night, last_night, freq="D"))
    store_cost = json.loads((DATA / "cost_sheet.json").read_text())["night_store_cost_per_store_per_night_inr"]
    total_night_store_cost = float(stores.night_enabled.sum() * store_cost * night_count)

    city_net = launch.groupby("city").agg(gmv=("gmv", "sum"), refunds=("refund_gmv", "sum"), net_gmv=("net_gmv", "sum")).sort_values("net_gmv", ascending=False)
    city_night = night.groupby("city").agg(variable_contribution=("variable_contribution", "sum"), night_orders=("order_id", "count"))
    city_night["night_store_cost"] = city_night.index.map(night_stores_by_city).fillna(0) * store_cost * night_count
    city_night["contribution_per_night_order"] = (city_night.variable_contribution - city_night.night_store_cost) / city_night.night_orders

    repeat_counts = night.groupby("customer_id").size()
    assignments = pd.read_csv(DATA / "experiment_assignment.csv").drop_duplicates("customer_id")
    experiment_counts = night.groupby("customer_id").size()
    assignments["night_orders"] = assignments.customer_id.map(experiment_counts).fillna(0)
    experiment = assignments.groupby("experiment_group").agg(assigned_users=("customer_id", "nunique"), night_orders=("night_orders", "sum"))
    experiment["night_orders_per_assigned_user"] = experiment.night_orders / experiment.assigned_users
    free_rate = float(experiment.loc["free_delivery", "night_orders_per_assigned_user"])
    control_rate = float(experiment.loc["control", "night_orders_per_assigned_user"])

    def on_time_pct(frame: pd.DataFrame) -> float:
        return float((frame.delivered_minutes <= frame.promised_minutes).mean() * 100)
    def refund_pct(frame: pd.DataFrame) -> float:
        return float((-frame.refund_gmv.sum() / frame.gmv.sum()) * 100)
    def cm_per_order(frame: pd.DataFrame, fixed: float = 0.0) -> float:
        return float((frame.variable_contribution.sum() - fixed) / len(frame))

    metrics = {
        **meta,
        "since_launch_delivered_orders": int(len(launch)),
        "since_launch_night_orders": int(len(night)),
        "since_launch_day_orders": int(len(day)),
        "night_order_share_pct": float(len(night) / len(launch) * 100),
        "night_aov_inr": float(night.gmv.mean()),
        "day_aov_inr": float(day.gmv.mean()),
        "night_on_time_pct": on_time_pct(night),
        "day_on_time_pct": on_time_pct(day),
        "night_contribution_per_order_inr": cm_per_order(night, total_night_store_cost),
        "day_contribution_per_order_inr": cm_per_order(day),
        "night_store_nights": night_count,
        "night_enabled_stores": int(stores.night_enabled.sum()),
        "total_night_store_cost_inr": total_night_store_cost,
        "night_repeat_rate_pct": float(repeat_counts.ge(2).mean() * 100),
        "night_repeat_customers": int(len(repeat_counts)),
        "night_repeat_customers_2plus": int(repeat_counts.ge(2).sum()),
        "night_refund_rate_pct": refund_pct(night),
        "day_refund_rate_pct": refund_pct(day),
        "city_net_gmv": city_net.reset_index().to_dict(orient="records"),
        "city_night_contribution": city_night.reset_index().to_dict(orient="records"),
        "most_negative_night_cm_city": str(city_night.contribution_per_night_order.idxmin()),
        "experiment": experiment.reset_index().to_dict(orient="records"),
        "experiment_lift_pct": float((free_rate / control_rate - 1) * 100),
    }
    return metrics


def main() -> None:
    OUT.mkdir(exist_ok=True)
    delivered, meta = load_and_clean()
    metrics = calculate_metrics(delivered, meta)
    delivered.to_csv(OUT / "cleaned_delivered_orders.csv", index=False)
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str))
    pd.DataFrame(metrics["city_net_gmv"]).to_csv(OUT / "city_net_gmv.csv", index=False)
    pd.DataFrame(metrics["city_night_contribution"]).to_csv(OUT / "city_night_contribution.csv", index=False)
    pd.DataFrame(metrics["experiment"]).to_csv(OUT / "experiment_results.csv", index=False)
    print(json.dumps(metrics, indent=2, default=str))

if __name__ == "__main__":
    main()
