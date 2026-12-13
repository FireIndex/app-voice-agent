-- The challan check (a later service; the web app shows it as "coming soon").
-- Demo data only: the licence, application and challan numbers are made up.
-- Run from the repo root. It is safe to run again: it never adds a row twice.
--   docker exec -i carfinder-db psql -U carfinder -d carfinder < data/challans.sql
-- build_tables.py does not touch this table.

-- One row per challan. A lookup can use the vehicle number, the driving licence number or the
-- licence's application number, so each row keeps all three.
-- Numbers are stored in capitals without spaces, so a lookup must clean the user's input first.
CREATE TABLE IF NOT EXISTS challans (
    challan_number      text PRIMARY KEY,   -- printed on the challan
    vehicle_number      text NOT NULL,      -- the number plate, for example UP14X8704
    vehicle_type        text NOT NULL,      -- bike or car
    licence_number      text,               -- the driver's licence, when the officer noted it
    application_number  text,               -- the application number of that licence
    offence             text NOT NULL,
    fine_rupees         integer NOT NULL,
    challan_date        date NOT NULL,
    place               text NOT NULL,
    status              text NOT NULL CHECK (status IN ('pending', 'paid'))
);

-- Every lookup is by one of these three numbers
CREATE INDEX IF NOT EXISTS challans_by_vehicle ON challans (vehicle_number);
CREATE INDEX IF NOT EXISTS challans_by_licence ON challans (licence_number);
CREATE INDEX IF NOT EXISTS challans_by_application ON challans (application_number);

-- The demo bike: two challans, one still to pay
INSERT INTO challans (
    challan_number, vehicle_number, vehicle_type, licence_number, application_number,
    offence, fine_rupees, challan_date, place, status
) VALUES
    ('UP1400000000001', 'UP14X8704', 'bike', 'UP1420190000001', '1400000001',
     'Riding without a helmet', 1000, '2026-10-18', 'Raj Nagar Extension, Ghaziabad', 'pending'),
    ('UP1400000000002', 'UP14X8704', 'bike', 'UP1420190000001', '1400000001',
     'Over speeding', 2000, '2026-11-29', 'Hapur Road, Ghaziabad', 'paid')
ON CONFLICT (challan_number) DO NOTHING;
