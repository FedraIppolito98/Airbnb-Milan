import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from milan_airbnb import host_concentration as hc
from milan_airbnb import neighbourhoods as nb
from milan_airbnb.revenue_estimate import parse_price, revenue_by_band

from .synthetic import make_listings, make_population

ROOT = Path(__file__).resolve().parents[1]
CROSSWALK = ROOT / "data" / "nil_crosswalk.csv"


@pytest.mark.parametrize("n, expected", [(1, "SM"), (2, "SM"), (3, "MH"), (10, "MH"), (11, "LH"), (268, "LH")])
def test_host_band_thresholds(n, expected):
    assert hc.host_band(n) == expected


def test_host_band_rejects_zero():
    with pytest.raises(ValueError):
        hc.host_band(0)


def test_only_entire_homes_are_kept():
    homes = hc.entire_homes(make_listings())
    assert len(homes) == 178
    assert set(homes["room_type"]) == {"Entire home/apt"}


def test_concentration_matches_hand_computed_values():
    table = hc.concentration_by_band(hc.entire_homes(make_listings())).set_index("code")
    assert table["hosts"].to_dict() == {"SM": 90, "MH": 6, "LH": 4}
    assert table["listings"].to_dict() == {"SM": 100, "MH": 30, "LH": 48}
    assert table["host_share_pct"].to_dict() == {"SM": 90.0, "MH": 6.0, "LH": 4.0}
    assert table["listing_share_pct"].to_dict() == {"SM": 56.2, "MH": 16.9, "LH": 27.0}


def test_band_uses_host_total_not_entire_home_count():
    """A host with 11 listings city-wide is large even if only 2 are entire homes."""
    df = pd.DataFrame(
        {"id": [1, 2], "host_id": [7, 7], "host_name": ["X", "X"], "room_type": ["Entire home/apt"] * 2,
         "calculated_host_listings_count": [11, 11], "neighbourhood_cleansed": ["DUOMO"] * 2}
    )
    assert set(hc.entire_homes(df)["host_band"]) == {"LH"}


def test_top_operators_sorted():
    top = hc.top_operators(hc.entire_homes(make_listings()), n=3)
    assert top["entire_home_listings"].tolist() == [12, 12, 12]
    assert list(top.columns) == ["host_id", "host_name", "entire_home_listings"]


def test_latest_residents_uses_only_most_recent_year():
    res = nb.latest_residents(make_population()).set_index("Nil")["Residenti"]
    assert res["Duomo"] == 15000 and res["Brera"] == 18000


def test_neighbourhood_table_values_and_filter():
    homes = nb.add_nil(hc.entire_homes(make_listings()), nb.read_crosswalk(CROSSWALK))
    assert nb.unmapped_neighbourhoods(homes) == []
    table = nb.neighbourhood_table(homes, nb.latest_residents(make_population()), min_listings=30).set_index("nil_comune")
    assert table.loc["Duomo", "entire_homes"] == 68
    assert table.loc["Duomo", "large_host_share_pct"] == 70.6
    assert table.loc["Duomo", "listings_per_100_residents"] == 0.45
    assert table.loc["Brera", "large_host_share_pct"] == 0.0
    # Isola has no population row: kept, but with empty resident figures.
    assert pd.isna(table.loc["Isola", "residents"]) and pd.isna(table.loc["Isola", "listings_per_100_residents"])
    # A higher threshold drops the small neighbourhood.
    strict = nb.neighbourhood_table(homes, nb.latest_residents(make_population()), min_listings=60)
    assert set(strict["nil_comune"]) == {"Duomo", "Brera"}


def test_unmapped_neighbourhood_is_reported_not_dropped_silently():
    df = hc.entire_homes(make_listings())
    df.loc[df["neighbourhood_cleansed"] == "ISOLA", "neighbourhood_cleansed"] = "ATLANTIS"
    assert nb.unmapped_neighbourhoods(nb.add_nil(df, nb.read_crosswalk(CROSSWALK))) == ["ATLANTIS"]


def test_centre_periphery_labels():
    table = pd.DataFrame(
        {"nil_comune": list("ABCD"), "entire_homes": [1000, 900, 40, 30], "large_host_share_pct": [60, 20, 55, 10]}
    )
    labels = nb.classify_centre_periphery(table).set_index("nil_comune")["category"].to_dict()
    assert labels == {"A": "expected_centre", "B": "other", "C": "professionalised_periphery", "D": "other"}


def test_crosswalk_file_is_consistent():
    cw = nb.read_crosswalk(CROSSWALK)
    assert cw["airbnb_neighbourhood"].is_unique
    assert len(cw) == 88
    assert (cw["review_flag"] == "conflicting_drafts").sum() == 6
    assert cw.loc[cw["match_type"] == "excluded", "comune_nil"].eq("").all()


def test_parse_price_and_revenue():
    assert parse_price(pd.Series(["$1,250.00", "$80.00"])).tolist() == [1250.0, 80.0]
    homes = pd.DataFrame({"id": [1, 2], "host_band": ["SM", "LH"], "price": ["$100.00", "$200.00"]})
    calendar = pd.DataFrame({"listing_id": [1] * 10 + [2] * 5, "available": ["f"] * 15})
    out = revenue_by_band(homes, calendar).set_index("host_band")
    assert out.loc["SM", "total_est_revenue"] == 1000.0
    assert out.loc["LH", "total_est_revenue"] == 1000.0
    assert out["revenue_share_pct"].sum() == pytest.approx(100.0)


def test_end_to_end_script(tmp_path):
    listings, population = tmp_path / "listings.csv", tmp_path / "pop.csv"
    make_listings().to_csv(listings, index=False)
    make_population().to_csv(population, sep=";", index=False)
    result = subprocess.run(
        [sys.executable, str(ROOT / "run_analysis.py"), "--listings", str(listings), "--population", str(population),
         "--crosswalk", str(CROSSWALK), "--tables-dir", str(tmp_path / "t"), "--figures-dir", str(tmp_path / "f")],
        capture_output=True, text=True, cwd=ROOT,
    )
    assert result.returncode == 0, result.stderr
    for name in ("concentration_by_band.png", "top_operators.png", "large_host_share_by_nil.png", "centre_vs_periphery.png"):
        assert (tmp_path / "f" / name).stat().st_size > 5000
    assert (tmp_path / "t" / "neighbourhoods.csv").exists()
