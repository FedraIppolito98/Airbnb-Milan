"""Shared constants: host-size bands, thresholds and the chart palette."""

# Host-size bands. The thresholds follow the small / medium / large host
# classification of the Politecnico di Torino report on Airbnb hosts in Italy
# ("Chi gestisce davvero il mercato Airbnb?", 2025, 2024 data), so that Milan
# can be compared with the national figure.
#   SM = small host  : 1-2 listings
#   MH = medium host : 3-10 listings
#   LH = large host  : more than 10 listings
HOST_BANDS = (
    ("SM", 1, 2),
    ("MH", 3, 10),
    ("LH", 11, None),
)
BAND_LABELS = {
    "SM": "Small host (1-2 listings)",
    "MH": "Medium host (3-10 listings)",
    "LH": "Large host (>10 listings)",
}

# Neighbourhoods (NIL) with fewer entire-home listings than this are dropped
# from neighbourhood comparisons: shares computed on a handful of listings
# are mostly noise.
MIN_LISTINGS_PER_NEIGHBOURHOOD = 30

# Chart palette.
CREAM = "#ffeb99"
DARK = "#2b1a10"
BORDEAUX = "#b10039"

ENTIRE_HOME = "Entire home/apt"
