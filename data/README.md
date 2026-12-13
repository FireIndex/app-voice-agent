# Data

All listing data comes from one Kaggle dataset. Two scripts build every table from it.
Nothing is edited by hand, so the database can be rebuilt at any time.

## Files in `data/raw/` (not committed)

Download from the [Used Cars Dataset on Kaggle](https://www.kaggle.com/datasets/sukritchatterjee/used-cars-dataset-cardekho).
Never use the dataset's images: the app draws its own car pictures (`web/cars.js`).

| File | Used? |
| --- | --- |
| `cars_details_merges.csv` | **Yes.** The source for everything: 37,814 listings, 140 columns |
| `cars_data_clean.csv` | No. The dataset author's own cleaned copy, all in lowercase. We do our own cleaning |
| `feature_dictionary.csv` | No. Column descriptions. Some are wrong: `dvn` is the car's full name |

## Build the database

```bash
uv run python data/load_raw.py       # Step 1: CSV -> raw_listings (unchanged, ~10 s)
uv run python data/build_tables.py   # Step 2: raw_listings -> variants + listings (~8 s)
```

The challan check has its own demo table, which the two steps never touch. Running it again
resets the table to its demo rows:

```bash
docker exec -i carfinder-db psql -U carfinder -d carfinder < data/challans.sql
```

All three are safe to run again. Step 2 prints the demo checks at the end. It also writes
the name lists the API accepts: `feature_names.txt` (165), `carmaker_names.txt` (42) and
`model_names.txt` (374), so commit them again after a rebuild that changes a name.

## Tables

| Table | Rows | What it holds |
| --- | --- | --- |
| `raw_listings` | 37,814 | The CSV as it is (all text), plus `raw_row`, the row number |
| `variants` | 4,548 | One row per variant: specs, the five feature lists and `all_features` |
| `listings` | 37,624 | One row per car for sale. `listing_id` is the raw row number |
| `visit_requests` | grows | Demo visit requests saved by `request_visit`. A rebuild keeps them |
| `challans` | 2 | Demo challans for the challan check: bike UP14X8704, found by its vehicle, licence or challan number |

Every column is explained in [schema.sql](schema.sql) and [challans.sql](challans.sql).

**Checking a feature ("AC hai?").** `all_features` is a list of names, so the check is one line:

```sql
SELECT all_features ? 'Air Conditioner' AS has_ac
FROM listings JOIN variants USING (variant_id)
WHERE listing_id = 777;
```

In Python it is `"Air Conditioner" in variant["all_features"]`. All 165 names are in
[feature_names.txt](feature_names.txt). 95 variants have no features listed: for them the answer
is always "that's not in our data".

The `check_feature` tool ([api/check_feature.py](../api/check_feature.py)) does this check. An LLM
first picks the names from feature_names.txt that the question asks about ("chamde ki seat" means
"Leather Seats"), so the list must stay the exact names in the data.

## Cleaning rules (in `build_tables.py`)

- Dropped 135 duplicates: same car, city, year, km, price and colour. The first one is kept.
- Dropped 24 listings priced under ₹50,000 or over ₹2 crore (one is ₹55 crore, a typo).
- Dropped 15 listings with more than 5 lakh km.
- Dropped 19 listings with no body type.
- Every number has one unit, written in the column name (`power_bhp`, `top_speed_kmph`, ...).
  The raw data mixes spellings such as "kmph", "km/hr" and "km/h"; only the number is kept.
- Power in PS is changed to bhp, and torque in kgm to Nm.
- Mileage is a number plus `mileage_unit`: km/kg for CNG cars (even where the raw data says
  "kmpl"), kmpl for the rest. Electric cars have no mileage.
- Boot space uses the first number ("385/1405" becomes 385). A 0 counts as missing.
- 0 to 100 km/h in more than 30 seconds is a data mistake, so it is left empty.
- Some features have two names: "Eletronic Stability Control" and "Vehicle Stability Control
  System" (984 variants list only the second), and "Automatic Head Lamps" and "Automatic Driving
  Lights". A car with one name gets both in `all_features`. A car with "Smart Access Card Entry"
  also gets "Keyless Entry", but not the other way round. The rules are in `ALSO_HAS`.
- A variant's specs come from its first listing. They are the same in all its listings for 99.8%
  of variants.
- 81 variant names were spelled with the words in a different order ("CNG LXI" and "LXI CNG").
  They now use the spelling most listings use.
- 20 variants had the same name, specs and features as another one, so they were merged into it.
  Variants with the same name but different specs or features stay apart: they are usually
  different model years. For example, there are four "Maruti Wagon R LXI CNG" variants
  (2010 to 2023) with different mileage and feature lists.

## Known limits

- Different trims of one model often share the same specs and feature list in the raw data:
  316 groups, 714 variants. Examples are Wagon R LX and LXI, or Audi A3 Premium Plus and
  Technology. In real life the higher trim usually has more features. These variants are kept
  apart, because the name is what the seller listed. When the assistant compares such trims, it
  must say "our data shows the same features", never "they are the same".

## Demo subset (`listings.in_demo`)

500 listings from Delhi NCR: New Delhi 200 (the demo city), and Noida, Gurgaon and Ghaziabad
100 each (the "nearby cities"). Only 3% of Delhi listings are CNG, but the demo story searches for
a CNG car, so 1 in 6 demo listings is a CNG car. The pick is random but stays the same on every
run. To change it, edit `DEMO_CITIES` and `CNG_ONE_IN` in `build_tables.py`.

| Search in the demo subset | Found |
| --- | --- |
| CNG hatchback in New Delhi, up to ₹4 lakh, under 70,000 km (demo story) | 5: listings 777, 561, 24, 848, 828 |
| The same search in the nearby cities | 4: Noida 807 and 107, Gurgaon 425, Ghaziabad 243 |
| CNG sedan in New Delhi | 1: listing 335 |
| Automatic SUV in New Delhi, up to ₹2 lakh | 0 (none in the nearby cities either) |

**City names.** The data says "New Delhi" for all of Delhi and "Gurgaon" for Gurugram. Users will
say "Delhi" and "Gurugram". `search_listings` takes only the four names in the data, and its
schema tells the agent's LLM that "Delhi" means New Delhi and "Gurugram" means Gurgaon.

## Terms of use

The Kaggle page says: "This data is meant for academic and research purposes and should not be
used for commercial purposes."

What this means for us:

- This is a non-commercial portfolio demo, so using the data is fine. Never sell it or use it in
  a paid product.
- Do not commit the CSV files or the built tables to GitHub. People download the data from Kaggle.
- Credit the dataset in the main README, with a link to its Kaggle page.

## Exploration notes

- 37,814 rows, 140 columns, 617 cities, 46 carmakers.
- Body type: 15,054 hatchbacks, 10,543 sedans, 9,818 SUVs. Fuel: 21,773 petrol, 14,630 diesel,
  1,076 CNG. 85% of sellers are dealers.
- Mostly empty columns: ground clearance (94% empty), compression ratio (73%), bore and stroke (67%).
- Odd values: prices from ₹11,963 to ₹55 crore, km up to 63 lakh, make years from 1983 to 2023.
- Messy spellings in feature names, for example "Centeral Locking". They stay: the LLM still picks
  the right name for "central locking".
