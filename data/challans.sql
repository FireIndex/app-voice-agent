-- The challan check: traffic challans, found by api/check_challans.py.
-- Demo data only: the licence and challan numbers are made up.
-- Run from the repo root. Running it again resets the table to these demo rows.
--   docker exec -i carfinder-db psql -U carfinder -d carfinder < data/challans.sql
-- build_tables.py does not touch this table.

DROP TABLE IF EXISTS challans;

-- One row per challan. A lookup can use the vehicle number, the driving licence number or the
-- challan number, so each row keeps all three.
-- Numbers are stored in capitals without spaces, so a lookup must clean the user's input first.
CREATE TABLE challans (
    challan_number  text PRIMARY KEY,   -- printed on the challan
    vehicle_number  text NOT NULL,      -- the number plate, for example UP14X8705
    vehicle_type    text NOT NULL,      -- bike or car
    licence_number  text,               -- the driver's licence, when the officer noted it
    offence         text NOT NULL,
    fine_rupees     integer NOT NULL,
    challan_date    date NOT NULL,
    place           text NOT NULL,
    status          text NOT NULL CHECK (status IN ('pending', 'paid'))
);

-- A lookup by vehicle or licence number (the challan number has its own index: the key)
CREATE INDEX challans_by_vehicle ON challans (vehicle_number);
CREATE INDEX challans_by_licence ON challans (licence_number);

-- The demo bike: two challans, one still to pay
INSERT INTO challans (
    challan_number, vehicle_number, vehicle_type, licence_number,
    offence, fine_rupees, challan_date, place, status
) VALUES
    ('UP1400000000001', 'UP14X8705', 'bike', 'UP1420190000001',
     'Riding without a helmet', 1000, '2026-10-18', 'Raj Nagar Extension, Ghaziabad', 'pending'),
    ('UP1400000000002', 'UP14X8705', 'bike', 'UP1420190000001',
     'Over speeding', 2000, '2026-11-29', 'Hapur Road, Ghaziabad', 'paid');
