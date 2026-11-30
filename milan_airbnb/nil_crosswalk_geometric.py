"""Build a legacy-NIL -> current-NIL crosswalk by spatial join.

Inside Airbnb uses the legacy NIL boundaries; the City of Milan's datasets use the
current (PGT 2030) boundaries. For each legacy NIL this script takes its centroid
and finds the current NIL that contains it.

Use it to check `data/nil_crosswalk.csv`, especially rows flagged `review_flag`.
A centroid is a heuristic: when a legacy area was split across several current
NILs, the centroid lands in only one of them.

Requires `geopandas` and internet access.
    python -m milan_airbnb.nil_crosswalk_geometric --out crosswalk_geometric.csv
"""

import argparse

import geopandas as gpd

LEGACY_NIL_URL = (
    "https://dati.comune.milano.it/dataset/e5a0d956-2eff-454d-b0ea-659cb7b55c0b/"
    "resource/af78bd3f-ea45-403a-8882-91cca05087f0/download/nilzone.geojson"
)
CURRENT_NIL_URL = (
    "https://dati.comune.milano.it/dataset/e8e765fc-d882-40b8-95d8-16ff3d39eb7c/"
    "resource/9c4e0776-56fc-4f3d-8a90-f4992a3be426/download/ds964_nil_wm.geojson"
)


def build_crosswalk(legacy_url: str = LEGACY_NIL_URL, current_url: str = CURRENT_NIL_URL):
    legacy = gpd.read_file(legacy_url)
    current = gpd.read_file(current_url).to_crs(legacy.crs)

    centroids = legacy[["NIL"]].copy()
    centroids["geometry"] = legacy.geometry.centroid
    centroids = gpd.GeoDataFrame(centroids, geometry="geometry", crs=legacy.crs)

    # Column 'NIL' exists in both layers: geopandas suffixes them _left / _right.
    match = gpd.sjoin(centroids, current[["NIL", "geometry"]], how="left", predicate="within")
    return match[["NIL_left", "NIL_right"]].rename(
        columns={"NIL_left": "airbnb_neighbourhood", "NIL_right": "comune_nil"}
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="crosswalk_geometric.csv")
    args = parser.parse_args()
    table = build_crosswalk()
    table.to_csv(args.out, index=False)
    print(table.to_string(index=False))
