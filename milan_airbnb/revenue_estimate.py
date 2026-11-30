"""Exploratory: rough revenue and occupancy estimate by host band.

Not used for the headline findings. Treat the output as an order-of-magnitude
indication, never as a tax or income figure. Known limits:

- `calendar.available == "f"` mixes nights that were booked with nights the host
  blocked manually, so occupancy is overestimated.
- Revenue = current listing price x unavailable nights, i.e. a constant price all
  year with no seasonality and no long-stay discounts.
- Inside Airbnb's `price` column already holds euros even though it is written
  with a "$" sign, so no currency conversion is applied.
"""

import pandas as pd


def parse_price(price: pd.Series) -> pd.Series:
    return price.astype(str).str.replace("$", "", regex=False).str.replace(",", "", regex=False).astype(float)


def revenue_by_band(homes: pd.DataFrame, calendar: pd.DataFrame, days_in_year: int = 365) -> pd.DataFrame:
    unavailable = (
        calendar[calendar["available"] == "f"].groupby("listing_id").size().rename("unavailable_nights").reset_index()
    )
    data = homes.assign(price_eur=parse_price(homes["price"])).merge(
        unavailable, left_on="id", right_on="listing_id", how="left"
    )
    data["unavailable_nights"] = data["unavailable_nights"].fillna(0)
    data["est_revenue"] = data["price_eur"] * data["unavailable_nights"]
    data["est_occupancy_pct"] = data["unavailable_nights"] / days_in_year * 100

    out = (
        data.groupby("host_band")
        .agg(
            listings=("id", "count"),
            mean_unavailable_nights=("unavailable_nights", "mean"),
            mean_est_occupancy_pct=("est_occupancy_pct", "mean"),
            mean_est_annual_revenue=("est_revenue", "mean"),
            total_est_revenue=("est_revenue", "sum"),
        )
        .round(1)
    )
    out["revenue_share_pct"] = (out["total_est_revenue"] / out["total_est_revenue"].sum() * 100).round(1)
    return out.reset_index()
