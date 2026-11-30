"""Run the full analysis: headline tables and figures.

    python run_analysis.py --listings data/listings.csv.gz \
                           --population data/ds27_pop_sto_quartiere.csv \
                           [--calendar data/calendar.csv.gz]
"""

import argparse
from pathlib import Path

import pandas as pd

from milan_airbnb import charts, host_concentration as hc, neighbourhoods as nb
from milan_airbnb.revenue_estimate import revenue_by_band


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--listings", required=True, help="Inside Airbnb listings.csv(.gz), Milan")
    p.add_argument("--population", required=True, help="City of Milan ds27_pop_sto_quartiere.csv")
    p.add_argument("--crosswalk", default="data/nil_crosswalk.csv")
    p.add_argument("--calendar", help="Inside Airbnb calendar.csv(.gz); enables the exploratory revenue estimate")
    p.add_argument("--tables-dir", default="outputs/tables")
    p.add_argument("--figures-dir", default="figures")
    a = p.parse_args()

    tables, figures = Path(a.tables_dir), Path(a.figures_dir)
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    listings = pd.read_csv(a.listings, low_memory=False)
    homes = hc.entire_homes(listings)

    # 1. Host concentration
    concentration = hc.concentration_by_band(homes)
    concentration.to_csv(tables / "concentration_by_band.csv", index=False)
    charts.plot_concentration(concentration, figures / "concentration_by_band.png")
    print("\nHost share vs listing share")
    print(concentration.to_string(index=False))

    # 2. Largest operators
    operators = hc.top_operators(homes)
    operators.to_csv(tables / "top_operators.csv", index=False)
    charts.plot_top_operators(operators, figures / "top_operators.png")
    print("\nLargest host accounts")
    print(operators.head(5).to_string(index=False))

    # 3. Neighbourhoods
    crosswalk = nb.read_crosswalk(a.crosswalk)
    homes_nil = nb.add_nil(homes, crosswalk)
    unmapped = nb.unmapped_neighbourhoods(homes_nil)
    if unmapped:
        print("\nNeighbourhoods left out of the NIL analysis (no crosswalk match):", unmapped)

    table = nb.neighbourhood_table(homes_nil, nb.latest_residents(nb.read_population(a.population)))
    table.to_csv(tables / "neighbourhoods.csv", index=False)
    charts.plot_large_host_share(table, figures / "large_host_share_by_nil.png")
    charts.plot_centre_periphery(nb.classify_centre_periphery(table), figures / "centre_vs_periphery.png")
    no_pop = table[table["residents"].isna()]["nil_comune"].tolist()
    if no_pop:
        print("\nNILs without a population match (check names):", no_pop)
    print("\nNILs with the highest large-host share")
    print(table.head(5).to_string(index=False))

    # 4. Optional exploratory revenue estimate
    if a.calendar:
        calendar = pd.read_csv(a.calendar, low_memory=False)
        revenue = revenue_by_band(homes, calendar)
        revenue.to_csv(tables / "revenue_estimate_by_band.csv", index=False)
        print("\nExploratory revenue estimate by band (see revenue_estimate.py for limits)")
        print(revenue.to_string(index=False))


if __name__ == "__main__":
    main()
