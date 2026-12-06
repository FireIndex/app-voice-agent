-- Clean tables. data/build_tables.py drops and rebuilds them from raw_listings.
-- Never edit these rows by hand: change the script and rebuild instead.

DROP TABLE IF EXISTS listings;
DROP TABLE IF EXISTS variants;

-- One row per car variant, for example "Maruti Wagon R LXI CNG".
-- Many listings can share one variant.
CREATE TABLE variants (
    variant_id          integer PRIMARY KEY,  -- centralVariantId in the raw data
    name                text NOT NULL,        -- full name, for example "Maruti Wagon R LXI CNG"
    carmaker            text NOT NULL,
    model               text NOT NULL,
    variant             text NOT NULL,
    body_type           text NOT NULL,        -- Hatchback, Sedan, SUV, MUV, ...
    fuel                text NOT NULL,        -- Petrol, Diesel, CNG, LPG or Electric
    transmission        text NOT NULL,        -- Manual or Automatic
    engine_cc           integer,
    power_bhp           real,
    torque_nm           real,
    seats               integer,
    boot_space_litres   integer,
    ground_clearance_mm integer,
    top_speed_kmph      integer,
    acceleration_seconds real,                -- 0 to 100 km/h
    mileage             real,                 -- empty for electric cars
    mileage_unit        text,                 -- kmpl, or km/kg for CNG
    top_features        jsonb NOT NULL,       -- each feature column is a list of names
    comfort_features    jsonb NOT NULL,
    interior_features   jsonb NOT NULL,
    exterior_features   jsonb NOT NULL,
    safety_features     jsonb NOT NULL,
    all_features        jsonb NOT NULL        -- the five lists together, no repeats, plus ALSO_HAS in build_tables.py
);

-- One row per car for sale.
CREATE TABLE listings (
    listing_id   integer PRIMARY KEY,         -- row number in the raw CSV (raw_listings.raw_row)
    variant_id   integer NOT NULL REFERENCES variants (variant_id),
    city         text NOT NULL,
    state        text NOT NULL,
    make_year    integer NOT NULL,
    km_driven    integer NOT NULL,
    owner_count  integer NOT NULL,            -- 1 = first owner, 2 = second owner, 0 = unregistered
    seller_type  text NOT NULL,               -- dealer or individual
    listed_price integer NOT NULL,            -- in rupees, as listed in March 2023
    colour       text,
    in_demo      boolean NOT NULL             -- true = part of the demo subset
);
