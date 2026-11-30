"""How concentrated is the management of entire-home listings?

"Control" in this project always means *management concentration*: how many
listings sit behind the same host account. It does not measure legal
ownership, which Inside Airbnb data cannot show.
"""

import pandas as pd

from .config import BAND_LABELS, ENTIRE_HOME, HOST_BANDS


def host_band(n_listings: int) -> str:
    """Return the band code (SM / MH / LH) for a host with `n_listings` listings."""
    for code, low, high in HOST_BANDS:
        if n_listings >= low and (high is None or n_listings <= high):
            return code
    raise ValueError(f"Invalid listing count: {n_listings!r}")


def entire_homes(listings: pd.DataFrame) -> pd.DataFrame:
    """Keep entire homes/apartments and tag each listing with its host band.

    The band comes from `calculated_host_listings_count`, the number of listings
    the host runs in the city according to Inside Airbnb. It counts every room
    type, so a host with 11 listings (of which 3 are entire homes) is a large host.
    """
    homes = listings[listings["room_type"] == ENTIRE_HOME].copy()
    homes["host_band"] = homes["calculated_host_listings_count"].apply(host_band)
    return homes


def concentration_by_band(homes: pd.DataFrame) -> pd.DataFrame:
    """Share of distinct hosts versus share of listings, for each host band.

    This is the core comparison: a small group of hosts (LH) holding a share of
    listings far larger than their share of hosts.
    """
    hosts = homes.drop_duplicates("host_id").groupby("host_band")["host_id"].nunique()
    listings = homes.groupby("host_band")["id"].count()

    table = pd.DataFrame({"hosts": hosts, "listings": listings}).fillna(0).astype(int)
    table = table.reindex([code for code, _, _ in HOST_BANDS]).fillna(0).astype(int)
    table["host_share_pct"] = (table["hosts"] / table["hosts"].sum() * 100).round(1)
    table["listing_share_pct"] = (table["listings"] / table["listings"].sum() * 100).round(1)
    table.insert(0, "band", [BAND_LABELS[c] for c in table.index])
    return table.reset_index().rename(columns={"host_band": "code"})


def top_operators(homes: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Hosts with the most entire-home listings.

    A host account is not necessarily one company, and two accounts can belong to
    the same operator. Identifying who is behind an account needs outside
    sources and is deliberately not automated here.
    """
    return (
        homes.groupby(["host_id", "host_name"])
        .size()
        .reset_index(name="entire_home_listings")
        .sort_values("entire_home_listings", ascending=False)
        .head(n)
        .reset_index(drop=True)
    )
