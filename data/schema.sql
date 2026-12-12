-- The tables. data/build_tables.py runs this file: it drops and rebuilds listings and variants
-- from raw_listings, and keeps visit_requests (at the end).
-- Never edit listings or variants by hand: change the script and rebuild instead.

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

-- Demo visit requests (Level 4, FR-18 and FR-19). Not rebuilt: CREATE ... IF NOT EXISTS keeps
-- the saved rows when build_tables.py runs again. No foreign key to listings, so listings can
-- still be dropped and rebuilt; api/request_visit.py checks that the listing exists.
CREATE TABLE IF NOT EXISTS visit_requests (
    request_id   serial PRIMARY KEY,
    session_id   text NOT NULL,               -- the chat the request came from
    listing_id   integer NOT NULL,
    city         text NOT NULL,               -- the listing's city
    visit_date   date NOT NULL,
    contact      text NOT NULL,               -- the app's demo contact, never the visitor's details
    created_at   timestamptz NOT NULL DEFAULT now(),
    -- The same request twice (a retry) finds the first row instead of saving a second one
    UNIQUE (session_id, listing_id, visit_date)
);
