-- ============================================================
-- V19__add_entity_fields_and_reference_sequences.sql
-- Adds nullable business fields to app_user, vehicle, alert and
-- intervention, plus the reference sequences used to generate the
-- business references of alerts and interventions.
--
-- Design notes:
--   * Every new column is NULLABLE so existing rows stay valid.
--   * No UPDATE / backfill: existing rows keep NULL in the new
--     columns.
--   * alert.ref / intervention.ref uniqueness is enforced with a
--     PARTIAL unique index (WHERE ref IS NOT NULL) so that many
--     legacy rows with NULL references remain allowed while two
--     non-null references can never collide.
--   * A PostgreSQL sequence provides the collision-safe numeric
--     source for the application-side reference generation (the
--     service formats the sequence value into '#ALT-....' /
--     '#INT-....'). Sequences only feed NEW rows; they do not touch
--     existing data.
-- ============================================================

-- ---------------------------------
-- TABLE: app_user
-- ---------------------------------
ALTER TABLE app_user
    ADD COLUMN phone_number  VARCHAR(50);

ALTER TABLE app_user
    ADD COLUMN date_of_birth DATE;

COMMENT ON COLUMN app_user.phone_number IS
    'Optional contact phone number (nullable, no validation enforced at DB level)';
COMMENT ON COLUMN app_user.date_of_birth IS
    'Optional date of birth (nullable)';

-- ---------------------------------
-- TABLE: vehicle
-- ---------------------------------
ALTER TABLE vehicle
    ADD COLUMN year_of_construction INTEGER;

ALTER TABLE vehicle
    ADD COLUMN fuel_type VARCHAR(50);

ALTER TABLE vehicle
    ADD COLUMN gearbox_type VARCHAR(50);

-- CHECK constraints mirror the V1 convention for enum-backed columns.
-- NULL passes a CHECK constraint, so existing vehicles remain valid.
ALTER TABLE vehicle
    ADD CONSTRAINT chk_vehicle_fuel_type
        CHECK (fuel_type IN ('DIESEL', 'PETROL', 'HYBRID', 'ELECTRIC'));

ALTER TABLE vehicle
    ADD CONSTRAINT chk_vehicle_gearbox_type
        CHECK (gearbox_type IN ('MANUAL', 'AUTOMATIC'));

COMMENT ON COLUMN vehicle.year_of_construction IS
    'Optional year the vehicle was manufactured (nullable)';
COMMENT ON COLUMN vehicle.fuel_type IS
    'Optional fuel type: DIESEL, PETROL, HYBRID or ELECTRIC (nullable)';
COMMENT ON COLUMN vehicle.gearbox_type IS
    'Optional gearbox type: MANUAL or AUTOMATIC (nullable)';

CREATE INDEX IF NOT EXISTS idx_vehicle_fuel_type ON vehicle (fuel_type);
CREATE INDEX IF NOT EXISTS idx_vehicle_gearbox_type ON vehicle (gearbox_type);

-- ---------------------------------
-- TABLE: alert
-- ---------------------------------
ALTER TABLE alert
    ADD COLUMN title VARCHAR(255);

ALTER TABLE alert
    ADD COLUMN ref VARCHAR(50);

COMMENT ON COLUMN alert.title IS
    'Optional human-readable alert title provided by the caller (nullable)';
COMMENT ON COLUMN alert.ref IS
    'Optional unique business reference, e.g. #ALT-0842-P0217. Generated for new '
        'alerts only; NULL for legacy rows.';

-- Partial unique index: allows any number of NULL references but
-- forbids duplicate non-null references.
CREATE UNIQUE INDEX uq_alert_ref ON alert (ref) WHERE ref IS NOT NULL;

-- ---------------------------------
-- TABLE: intervention
-- ---------------------------------
ALTER TABLE intervention
    ADD COLUMN title VARCHAR(255);

ALTER TABLE intervention
    ADD COLUMN ref VARCHAR(50);

COMMENT ON COLUMN intervention.title IS
    'Optional human-readable intervention title provided by the caller (nullable)';
COMMENT ON COLUMN intervention.ref IS
    'Optional unique business reference, e.g. #INT-0842-P0217. Generated for new '
        'interventions only; NULL for legacy rows.';

CREATE UNIQUE INDEX uq_intervention_ref ON intervention (ref) WHERE ref IS NOT NULL;

-- ---------------------------------
-- SEQUENCES for reference generation
-- ---------------------------------
-- Monotonic, collision-safe counters consumed by the application via
-- SELECT nextval(...). Existing rows are untouched.
CREATE SEQUENCE alert_ref_seq START WITH 1 INCREMENT BY 1;

CREATE SEQUENCE intervention_ref_seq START WITH 1 INCREMENT BY 1;
