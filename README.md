# Who runs Milan's short-term rentals?

Host-concentration analysis of Airbnb entire-home listings in Milan, using public
[Inside Airbnb](https://insideairbnb.com) data and City of Milan open data.

**Question:** is Milan's short-term rental market made of people renting out their own
home now and then, or of a small group of professional operators?

The analysis was first published as an Instagram carousel (in Italian) for a data-driven
page on housing and inequality. This repository holds the code behind it.

## Findings

On the Inside Airbnb snapshot used for the published post (see [`data/README.md`](data/README.md)):

| Host group | Share of hosts | Share of entire-home listings |
|---|---|---|
| Small hosts (1-2 listings) | 89.2 % (9,342 accounts) | 45.0 % |
| Large hosts (>10 listings) | 2.6 % (268 accounts) | 39.6 % |

- Small hosts are almost 35 times more numerous than large hosts (9,342 vs 268 accounts), 
  yet together run a comparable share of listings (45.0 % vs 39.6 %).
- Large hosts run 39.6 % of Milan's entire homes. The Politecnico di Torino report
  *"Chi gestisce davvero il mercato Airbnb?"* (2025, 2024 data) puts the national
  figure at about 25 %, using the same host-size thresholds.
- The two largest accounts run 481 and 473 entire-home listings.
- Large-host share is highest in Duomo (60.7 %), Guastalla (52.9 %), Magenta - S.Vittore
  (52.2 %) and Brera (48.3 %), but it is also high in some
  peripheral neighbourhoods with few listings.

These numbers were reproduced by running `run_analysis.py` on the Inside Airbnb snapshot used for the post (scraped 25 June - 3 July 2026); 
the tests check the logic on synthetic data (see [Testing](#testing)).

## Figures

![Host share vs listing share](figures/figures/concentration_by_band.png)

![Large-host share by neighbourhood](figures/figures/large_host_share_by_nil.png)

![Centre vs periphery](figures/figures/centre_vs_periphery.png)

![Largest host accounts](figures/figures/top_operators.png)

## Method

1. Keep `Entire home/apt` listings.
2. Band each host by `calculated_host_listings_count`: small (1-2), medium (3-10),
   large (>10). Thresholds match the Politecnico di Torino report so Milan can be
   compared with the national figure.
3. Compare each band's share of **distinct hosts** with its share of **listings**.
4. Per neighbourhood (NIL): share of entire homes run by large hosts, and entire-home
   listings per 100 residents. Inside Airbnb uses legacy NIL names and the City's
   population file uses current ones, so listings go through a crosswalk
   ([`data/nil_crosswalk.csv`](data/nil_crosswalk.csv)).
5. NILs with fewer than 30 entire homes are excluded from neighbourhood comparisons.

## Limitations

- **Management is not ownership.** The data shows how many listings sit behind one
  host account, not who legally owns the homes. A property manager can run units for
  many owners, so "control" here means operational concentration.
- **Accounts are not companies.** One operator can use several accounts, and the
  analysis does not merge them. Naming who is behind the largest accounts takes
  outside research and is not part of this code.
- **Inside Airbnb is scraped public data**, a snapshot rather than an official register,
  and it is not an exhaustive census of all short-term lets.
- **Band is based on the host's total listings in the city**, including private rooms,
  not only entire homes.
- **The NIL crosswalk is partly approximate.** Of 88 legacy neighbourhoods, 69 map with
  high confidence. Six (NAVIGLI, TICINESE, RIPAMONTI, S. SIRO, SACCO, VIALE MONZA) have
  conflicting mappings across drafts and are flagged `conflicting_drafts`, and 10 more
  are low confidence. Neighbourhood results involving them should be treated as
  indicative. [`milan_airbnb/nil_crosswalk_geometric.py`](milan_airbnb/nil_crosswalk_geometric.py)
  rebuilds a crosswalk by spatial join to check them.
- **Resident pressure** (listings per 100 residents) divides listings by residents, not
  by dwellings or households, and ignores that NILs differ in size and housing stock.
- **`revenue_estimate.py` is exploratory.** It overestimates occupancy and assumes a
  constant price, so it is not used for any headline finding.

## Reproduce

```bash
pip install -r requirements.txt

python run_analysis.py \
    --listings data/listings.csv.gz \
    --population data/ds27_pop_sto_quartiere.csv
    # --calendar data/calendar.csv.gz   (optional: exploratory revenue estimate)
```

Tables are written to `outputs/tables/` and figures to `figures/`.
Data download instructions are in [`data/README.md`](data/README.md); raw data is not
committed.

## Repository layout

```
milan_airbnb/
  host_concentration.py       host bands, host share vs listing share, top operators
  neighbourhoods.py           NIL crosswalk, population join, large-host share, centre/periphery
  charts.py                   figures
  revenue_estimate.py         exploratory revenue / occupancy proxy
  nil_crosswalk_geometric.py  rebuild the NIL crosswalk with geopandas (needs internet)
data/nil_crosswalk.csv        legacy NIL -> current NIL, with confidence and review flags
run_analysis.py               end-to-end script
tests/                        unit tests on a hand-checkable synthetic dataset
```

## Testing

```bash
pip install pytest
pytest
```

The tests build a 100-host synthetic dataset with the Inside Airbnb schema where every
expected share can be computed by hand. They cover the band thresholds, host vs listing
shares, the NIL join (including a neighbourhood with no population match, which must
stay visible rather than disappear), and an end-to-end run of `run_analysis.py`.

## License

Code: MIT, see [`LICENSE`](LICENSE). Check the terms of Inside Airbnb and the City of
Milan open data before redistributing the source data.

## Credits

Analysis, methodology and interpretation by Fedra Ippolito. Code, tests and documentation developed with AI assistance.
