# Data

All listing data comes from one Kaggle dataset. Scripts build every table from it; nothing is
edited by hand, so the whole database can be rebuilt at any time.

## 1. Download

- Dataset: [Used Cars Dataset on Kaggle](https://www.kaggle.com/datasets/sukritchatterjee/used-cars-dataset-cardekho)
  (about 38,000 listings, March 2023)
- Put the CSV in `data/raw/`. That folder is in `.gitignore`: the CSV is never committed.
- Do not download or use the dataset's images. The app uses placeholders.

## 2. Licence notes (fill in before using the data)

- Licence shown on the Kaggle page:
- Attribution it asks for:
- Is redistribution allowed? (decides whether a cleaned subset may go in the repo later):

The app never shows the source site's name or branding, and calls prices "listed prices" from
"2023 sample listings".

## 3. Pipeline (week 1)

| Step | Output | Notes |
| --- | --- | --- |
| Explore in Pandas | notes in this file | Row count, empty columns, duplicates, odd prices or km |
| Load the CSV unchanged | `raw_listings` table | Never edited, so you can always rebuild |
| Cleaning script | `variants` table | One row per variant: specs plus the five feature lists as JSON |
| Cleaning script | `listings` table | One row per listing, linked to its variant |
| Pick the demo subset | 3-4 cities, a few hundred listings | "CNG hatchback under Rs 4 lakh in Lucknow" gives several matches; another search gives 1; one gives none |
| Feature synonyms | small list | "AC" = "air conditioner", plus spelling fixes |

## 4. Exploration notes

- Rows:
- Columns:
- Empty or mostly empty columns:
- Duplicates:
- Odd prices or km:
- Cities with the most listings:
