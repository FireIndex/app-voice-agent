"""Step 2: build the clean tables from the raw table.

Run from the repo root:   uv run python data/build_tables.py
(Run data/load_raw.py first.)

It reads raw_listings and creates two tables (see data/schema.sql):
  variants: one row per car variant, with its specs and feature lists
  listings: one row per car for sale, linked to its variant
It also marks the demo subset (listings.in_demo) and writes the name lists that the API checks
values against: data/feature_names.txt, carmaker_names.txt and model_names.txt.
Running it again drops and rebuilds both tables.
"""

import ast
import os
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import JSONB

DATA_DIR = Path(__file__).parent
FEATURE_COLUMNS = [
    "top_features",
    "comfort_features",
    "interior_features",
    "exterior_features",
    "safety_features",
]
OWNER_COUNT = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "unregistered car": 0}

# The raw data gives some features two names, or one feature includes another.
# A car with the first feature also has the second, so all_features gets both.
ALSO_HAS = {
    "Eletronic Stability Control": "Vehicle Stability Control System",  # same thing, two names
    "Vehicle Stability Control System": "Eletronic Stability Control",
    "Automatic Head Lamps": "Automatic Driving Lights",  # same thing, two names
    "Automatic Driving Lights": "Automatic Head Lamps",
    "Smart Access Card Entry": "Keyless Entry",  # a smart card also opens the car without a key
}

# Demo subset: city -> how many listings to keep. New Delhi is the demo city.
# Noida, Gurgaon and Ghaziabad are the "nearby cities" the assistant can offer.
DEMO_CITIES = {"New Delhi": 200, "Noida": 100, "Gurgaon": 100, "Ghaziabad": 100}

# Only 3% of Delhi listings are CNG, but the demo story searches for a CNG car.
# So 1 in every 6 demo listings is picked from the CNG cars.
CNG_ONE_IN = 6

# Searches printed after every build, to check the demo subset still works.
DEMO_CHECKS = {
    "Demo story: CNG hatchback in New Delhi, up to Rs 4 lakh, under 70,000 km": (
        "city = 'New Delhi' AND fuel = 'CNG' AND body_type = 'Hatchback' "
        "AND listed_price <= 400000 AND km_driven < 70000"
    ),
    "One match: CNG sedan in New Delhi": (
        "city = 'New Delhi' AND fuel = 'CNG' AND body_type = 'Sedan'"
    ),
    "No match: automatic SUV in New Delhi, up to Rs 2 lakh": (
        "city = 'New Delhi' AND transmission = 'Automatic' AND body_type = 'SUV' "
        "AND listed_price <= 200000"
    ),
}


# ---------- small helpers that turn raw text into numbers ----------


def first_number(value: str) -> float | None:
    """'58.16bhp@6200rpm' -> 58.16, '3,70,000' -> 370000.0, '385/1405' -> 385.0, '' -> None"""
    match = re.search(r"\d+(\.\d+)?", value.replace(",", ""))
    return float(match.group()) if match else None


def to_int(value: str) -> int | None:
    """Like first_number, but a whole number. 0 counts as missing (for example 0 seats)."""
    number = first_number(value)
    return int(number) if number else None


def power_bhp(value: str) -> float | None:
    number = first_number(value)
    if number is None:
        return None
    if "ps" in value.lower() and "bhp" not in value.lower():
        number *= 0.986  # 1 PS = 0.986 bhp
    return round(number, 1)


def torque_nm(value: str) -> float | None:
    number = first_number(value)
    if number is None:
        return None
    # 1 kgm = 9.8 Nm. A "kgm" value above 100 is really in Nm (a mistake in the data).
    if "kgm" in value.lower() and number < 100:
        number *= 9.8
    return round(number, 1)


def add_implied_features(names: list[str]) -> list[str]:
    """['Vehicle Stability Control System'] ->
    ['Eletronic Stability Control', 'Vehicle Stability Control System'] (see ALSO_HAS)"""
    implied = {ALSO_HAS[name] for name in names if name in ALSO_HAS}
    return sorted(set(names) | implied)


# ---------- the build steps ----------


def drop_bad_rows(raw: pd.DataFrame) -> pd.DataFrame:
    price = raw["pu"].map(to_int)
    km = raw["km"].map(to_int)
    rules = {
        "same car listed twice": raw.duplicated(["dvn", "city_x", "myear", "km", "pu", "Color"]),
        "price under Rs 50,000 or over Rs 2 crore": ~price.between(50_000, 20_000_000),
        "more than 5 lakh km": km > 500_000,
        "no body type": raw["bt"] == "",
    }
    for reason, bad in rules.items():
        print(f"  dropped {bad.sum():4} rows: {reason}")
    any_rule = pd.concat(rules.values(), axis=1).any(axis=1)
    return raw[~any_rule]


def build_variants(rows: pd.DataFrame) -> pd.DataFrame:
    # Specs and features come from the first listing of each variant.
    # They are the same in all listings for 99.8% of variants.
    first = rows.drop_duplicates("centralVariantId")
    fuel = first["ft"]
    # "kmpl" means nothing for an electric car, so electric cars get no mileage
    mileage = first["mileage_new"].map(first_number).where(fuel != "Electric")
    variants = pd.DataFrame(
        {
            "variant_id": first["centralVariantId"].astype(int),
            "carmaker": first["oem"],
            "model": first["model"],
            "variant": first["variantName"].str.strip(),
            "body_type": first["bt"],
            "fuel": fuel,
            "transmission": first["tt"],
            "engine_cc": first["Displacement"].map(to_int),
            "power_bhp": first["Max Power"].map(power_bhp),
            "torque_nm": first["Max Torque"].map(torque_nm),
            "seats": first["Seating Capacity"].map(to_int),
            "boot_space_litres": first["Cargo Volumn"].map(to_int),
            "ground_clearance_mm": first["Ground Clearance Unladen"].map(to_int),
            # The raw data writes km/h as "kmph", "km/hr", "km/h" and more: keep only the number
            "top_speed_kmph": first["Top Speed"].map(to_int),
            # 0 to 100 km/h in more than 30 seconds is a mistake in the data (one says 44 s)
            "acceleration_seconds": first["Acceleration"].map(first_number).where(lambda s: s < 30),
            "mileage": mileage,
            # CNG mileage is per kg of gas, even where the raw data says "kmpl"
            "mileage_unit": fuel.map(lambda f: "km/kg" if f == "CNG" else "kmpl").where(
                mileage.notna()
            ),
        }
    )
    # The feature lists are stored as Python-style text: "['Air Conditioner', 'Heater']"
    for column in FEATURE_COLUMNS:
        variants[column] = first[column].map(ast.literal_eval)
    variants["all_features"] = variants[FEATURE_COLUMNS].apply(
        lambda row: sorted(set().union(*row)), axis=1
    )
    variants["all_features"] = variants["all_features"].map(add_implied_features)
    # pandas keeps whole-number columns with gaps as floats; "Int64" makes them integers again
    int_columns = [
        "engine_cc",
        "seats",
        "boot_space_litres",
        "ground_clearance_mm",
        "top_speed_kmph",
    ]
    variants[int_columns] = variants[int_columns].astype("Int64")
    return variants


def standardize_names(variants: pd.DataFrame, rows: pd.DataFrame) -> pd.DataFrame:
    """'LXI CNG' and 'CNG LXI' are the same name: use the spelling most listings use."""
    listing_count = rows["centralVariantId"].astype(int).value_counts()
    variants = variants.assign(listings=variants["variant_id"].map(listing_count))
    variants = variants.sort_values("listings", ascending=False)  # most-used spelling first
    old_names = variants["variant"]
    same_words = old_names.str.lower().str.split().map(sorted).str.join(" ")
    variants["variant"] = variants.groupby([variants["model"], same_words])["variant"].transform(
        "first"
    )
    print(f"  renamed {(variants['variant'] != old_names).sum()} variants to the common spelling")
    variants.insert(1, "name", variants["model"] + " " + variants["variant"])
    return variants.drop(columns="listings").sort_values("variant_id")


def merge_duplicate_variants(
    variants: pd.DataFrame, listings: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Variants with the same name, specs and features are one car: keep one ID.

    Variants with the same name but different specs or features stay apart. They are
    usually different model years, for example the Wagon R LXI CNG of 2010 and of 2019.
    """
    everything_but_id = variants.drop(columns="variant_id").map(str).agg("|".join, axis=1)
    kept_id = variants.groupby(everything_but_id)["variant_id"].transform("min")
    listings["variant_id"] = listings["variant_id"].map(dict(zip(variants["variant_id"], kept_id)))
    kept = variants[variants["variant_id"] == kept_id]
    print(f"  merged {len(variants) - len(kept)} duplicate variants into others")
    return kept, listings


def build_listings(rows: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "listing_id": rows["raw_row"].astype(int),
            "variant_id": rows["centralVariantId"].astype(int),
            "city": rows["city_x"].str.strip(),
            "state": rows["state"].str.title(),
            "make_year": rows["myear"].astype(int),
            "km_driven": rows["km"].map(to_int),
            "owner_count": rows["owner_type"].map(OWNER_COUNT),
            "seller_type": rows["utype"].str.lower(),
            "listed_price": rows["pu"].map(to_int),
            "colour": rows["Color"].str.strip().replace("", None),
        }
    )


def pick_demo_subset(listings: pd.DataFrame, variants: pd.DataFrame) -> pd.Series:
    fuel = listings["variant_id"].map(variants.set_index("variant_id")["fuel"])
    keep = []
    for city, size in DEMO_CITIES.items():
        in_city = listings[listings["city"] == city]
        is_cng = fuel[in_city.index] == "CNG"
        cng_count = size // CNG_ONE_IN
        # random_state=42 picks the same listings on every run
        cng = in_city[is_cng].sample(n=cng_count, random_state=42)
        others = in_city[~is_cng].sample(n=size - cng_count, random_state=42)
        keep += cng["listing_id"].tolist() + others["listing_id"].tolist()
    return listings["listing_id"].isin(keep)


def save(engine, variants: pd.DataFrame, listings: pd.DataFrame) -> None:
    json_columns = {column: JSONB for column in FEATURE_COLUMNS + ["all_features"]}
    with engine.begin() as conn:  # one transaction: all or nothing
        conn.exec_driver_sql((DATA_DIR / "schema.sql").read_text())
        variants.to_sql("variants", conn, if_exists="append", index=False, dtype=json_columns)
        listings.to_sql("listings", conn, if_exists="append", index=False)


def write_names(file_name: str, names: set[str], comment: str) -> None:
    """One name per line, sorted, after a # comment. api/names.py reads these files."""
    content = f"# {comment}\n" + "\n".join(sorted(names)) + "\n"
    (DATA_DIR / file_name).write_text(content, encoding="utf-8")
    print(f"Wrote {len(names)} names to data/{file_name}")


def write_name_lists(variants: pd.DataFrame) -> None:
    write_names(
        "feature_names.txt",
        set().union(*variants["all_features"]),
        "Every feature name in the data. api/check_feature.py picks from this list.",
    )
    write_names(
        "carmaker_names.txt",
        set(variants["carmaker"]),
        "Every carmaker in the data. search_listings takes only these.",
    )
    write_names(
        "model_names.txt",
        set(variants["model"]),
        "Every model in the data. search_listings takes only these.",
    )


def print_demo_checks(engine) -> None:
    print("\nDemo checks (demo subset only, cheapest first):")
    with engine.connect() as conn:
        for label, condition in DEMO_CHECKS.items():
            query = text(
                "SELECT listing_id, name, listed_price, km_driven "
                "FROM listings JOIN variants USING (variant_id) "
                f"WHERE in_demo AND {condition} ORDER BY listed_price"
            )
            found = conn.execute(query).all()
            print(f"  {label}: {len(found)} found")
            for row in found:
                print(
                    f"    listing {row.listing_id}: {row.name}, Rs {row.listed_price:,}, "
                    f"{row.km_driven:,} km"
                )


def main() -> None:
    load_dotenv()
    engine = create_engine(os.environ["DATABASE_URL"])

    raw = pd.read_sql_table("raw_listings", engine)
    print(f"Read {len(raw):,} raw rows.")
    rows = drop_bad_rows(raw)

    variants = standardize_names(build_variants(rows), rows)
    listings = build_listings(rows)
    variants, listings = merge_duplicate_variants(variants, listings)
    listings["in_demo"] = pick_demo_subset(listings, variants)

    save(engine, variants, listings)
    print(
        f"Saved {len(variants):,} variants and {len(listings):,} listings "
        f"({listings['in_demo'].sum()} in the demo subset)."
    )
    write_name_lists(variants)
    print_demo_checks(engine)


if __name__ == "__main__":
    main()
