# Data

Raw data is not committed. Download it into this folder.

| File | Source | Used for |
|---|---|---|
| `listings.csv.gz` | [Inside Airbnb, Milan](https://insideairbnb.com/get-the-data/) ("Detailed Listings data") | listings, hosts, neighbourhood labels |
| `calendar.csv.gz` | same page ("Detailed Calendar Data") | optional revenue estimate only |
| `ds27_pop_sto_quartiere.csv` | [City of Milan open data](https://dati.comune.milano.it) (historical resident population by NIL, dataset ds27) | residents per NIL |

**Snapshot used for the published results:** TODO: add the Inside Airbnb scrape date
(shown on the Inside Airbnb page for Milan). Results change between snapshots, so
numbers will not match the README exactly on a different one.

## Committed: `nil_crosswalk.csv`

Maps the legacy NIL names used by Inside Airbnb (`neighbourhood_cleansed`) to the current
NIL names in the City's datasets.

| Column | Meaning |
|---|---|
| `airbnb_neighbourhood` | Inside Airbnb label |
| `comune_nil` | current NIL name (empty = excluded) |
| `match_type` | `direct`, `merged`, `renamed`, `adjacent`, `possible_split`, `author_decision`, `needs_review`, `excluded` |
| `confidence` | `high`, `medium`, `low` |
| `review_flag` | `conflicting_drafts` where two working versions of the mapping disagreed |
| `note` | short explanation |

`PARCO AGRICOLO SUD` is excluded from the analysis because it has no reliable
counterpart.
