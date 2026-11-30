"""Tiny synthetic datasets with the Inside Airbnb / City of Milan schemas.

The numbers are chosen so every expected result can be checked by hand:

    band  hosts  listings   host share   listing share
    SM       90       100        90.0 %         56.2 %
    MH        6        30         6.0 %         16.9 %
    LH        4        48         4.0 %         27.0 %
    total   100       178

Large hosts all operate in DUOMO (48 of its 68 entire homes = 70.6 %).
"""

import pandas as pd


def make_listings() -> pd.DataFrame:
    rows = []
    next_id = [1]

    def add(host_id, name, count, neighbourhood, room="Entire home/apt", price="$100.00"):
        rows.append(
            dict(id=next_id[0], host_id=host_id, host_name=name, room_type=room,
                 calculated_host_listings_count=count, neighbourhood_cleansed=neighbourhood, price=price)
        )
        next_id[0] += 1

    host = [0]

    def new_host():
        host[0] += 1
        return host[0]

    # SM: 80 single-listing hosts -> 20 DUOMO, 30 BRERA, 30 ISOLA
    for hood, n in (("DUOMO", 20), ("BRERA", 30), ("ISOLA", 30)):
        for _ in range(n):
            add(new_host(), "Single", 1, hood)
    # SM: 10 hosts with 2 listings each, in ISOLA
    for _ in range(10):
        h = new_host()
        for _ in range(2):
            add(h, "Pair", 2, "ISOLA")
    # MH: 6 hosts x 5 listings, in BRERA
    for _ in range(6):
        h = new_host()
        for _ in range(5):
            add(h, "Mid", 5, "BRERA")
    # LH: 4 hosts x 12 listings, in DUOMO
    for k in range(4):
        h = new_host()
        for _ in range(12):
            add(h, f"Large{k}", 12, "DUOMO")
    # Noise that must be ignored: private rooms
    for _ in range(25):
        add(new_host(), "Room", 1, "DUOMO", room="Private room")
    return pd.DataFrame(rows)


def make_population() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Anno": [2023, 2024, 2024, 2024, 2024],
            "Nil": ["Duomo", "Duomo", "Duomo", "Duomo", "Brera"],
            "Residenti": [9999, 5000, 6000, 4000, 18000],  # Duomo 2024 = 15 000
        }
    )
