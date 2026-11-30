"""Neighbourhood (NIL) view: large-host share and pressure on residents.

Inside Airbnb labels listings with the *legacy* NIL names, while the City of
Milan's population file uses the current NIL names. `data/nil_crosswalk.csv`
translates between the two; see its `confidence` and `review_flag` columns.
"""

import re

import pandas as pd

from .config import MIN_LISTINGS_PER_NEIGHBOURHOOD


def _normalise(name: pd.Series) -> pd.Series:
    """Lower-case, collapse whitespace and unify apostrophes so names can be joined."""
    return (
        name.astype("string")
        .str.replace("’", "'", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .str.casefold()
    )


def read_crosswalk(path) -> pd.DataFrame:
    return pd.read_csv(path, dtype="string").fillna("")


def add_nil(homes: pd.DataFrame, crosswalk: pd.DataFrame) -> pd.DataFrame:
    """Add `nil_comune` (current NIL name) to the listings.

    Listings whose neighbourhood is excluded or missing from the crosswalk get no
    NIL and are left out of neighbourhood statistics. They are reported by
    `unmapped_neighbourhoods` rather than dropped silently.
    """
    mapping = dict(zip(crosswalk["airbnb_neighbourhood"], crosswalk["comune_nil"].replace("", pd.NA)))
    out = homes.copy()
    out["nil_comune"] = out["neighbourhood_cleansed"].map(mapping)
    return out


def unmapped_neighbourhoods(homes_with_nil: pd.DataFrame) -> list:
    missing = homes_with_nil[homes_with_nil["nil_comune"].isna() & homes_with_nil["neighbourhood_cleansed"].notna()]
    return sorted(missing["neighbourhood_cleansed"].unique())


def read_population(path) -> pd.DataFrame:
    """Read the City of Milan "historical population by NIL" file (ds27, ';'-separated)."""
    return pd.read_csv(path, sep=";")


def latest_residents(population: pd.DataFrame) -> pd.DataFrame:
    """Total residents per NIL in the most recent year of the file.

    The source splits residents by age, sex and citizenship, so rows are summed
    per NIL.
    """
    latest = population[population["Anno"] == population["Anno"].max()]
    return latest.groupby("Nil", as_index=False)["Residenti"].sum()


def neighbourhood_table(
    homes_with_nil: pd.DataFrame,
    residents: pd.DataFrame,
    min_listings: int = MIN_LISTINGS_PER_NEIGHBOURHOOD,
) -> pd.DataFrame:
    """One row per NIL: listings, large-host share and listings per 100 residents.

    NILs with no population match keep their row with empty resident figures, so
    a failed join is visible instead of silently shrinking the table.
    """
    per_nil = (
        homes_with_nil.dropna(subset=["nil_comune"])
        .groupby("nil_comune")
        .agg(
            entire_homes=("id", "count"),
            large_host_homes=("host_band", lambda s: int((s == "LH").sum())),
        )
        .reset_index()
    )
    per_nil["large_host_share_pct"] = (per_nil["large_host_homes"] / per_nil["entire_homes"] * 100).round(1)

    per_nil["_key"] = _normalise(per_nil["nil_comune"])
    res = residents.assign(_key=_normalise(residents["Nil"]))[["_key", "Residenti"]]
    table = per_nil.merge(res, on="_key", how="left").drop(columns="_key")
    table = table.rename(columns={"Residenti": "residents"})
    table["listings_per_100_residents"] = (
        table["entire_homes"] / table["residents"].where(table["residents"] > 0) * 100
    ).round(2)

    table = table[table["entire_homes"] >= min_listings]
    return table.sort_values("large_host_share_pct", ascending=False).reset_index(drop=True)


def classify_centre_periphery(table: pd.DataFrame) -> pd.DataFrame:
    """Label NILs by listing volume and large-host share, both against their medians.

    - professionalised_periphery: few listings, but a high large-host share
    - expected_centre:            many listings and a high large-host share
    - other:                      large-host share at or below the median
    """
    median_volume = table["entire_homes"].median()
    median_share = table["large_host_share_pct"].median()
    out = table.copy()

    def label(row):
        if row["large_host_share_pct"] <= median_share:
            return "other"
        return "professionalised_periphery" if row["entire_homes"] < median_volume else "expected_centre"

    out["category"] = out.apply(label, axis=1)
    return out
