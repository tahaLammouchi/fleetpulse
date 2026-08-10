-- ============================================================
-- V6__recreate_telemetry_readings.sql
-- Recreate telemetry schema with environment + sensor data
-- ============================================================

-- ============================================================
-- 1. Remove dependent continuous aggregate
-- ============================================================

DROP MATERIALIZED VIEW IF EXISTS telemetry_hourly CASCADE;


-- ============================================================
-- 2. Remove old hypertable
-- ============================================================

DROP TABLE IF EXISTS telemetry_readings CASCADE;


-- ============================================================
-- 3. Create telemetry table
-- ============================================================

CREATE TABLE telemetry_readings (
                                    time                    TIMESTAMPTZ NOT NULL,
                                    vehicle_id              UUID NOT NULL,

    -- Vehicle
                                    mileage                 DOUBLE PRECISION,

    -- Environment
                                    ambient_temperature     DOUBLE PRECISION,
                                    humidity                DOUBLE PRECISION,
                                    atmospheric_pressure    DOUBLE PRECISION,
                                    rain                    BOOLEAN,
                                    wind_speed              DOUBLE PRECISION,
                                    road_condition          VARCHAR(30),

    -- Sensors
                                    engine_temperature      DOUBLE PRECISION,
                                    oil_level               DOUBLE PRECISION,
                                    oil_pressure             DOUBLE PRECISION,
                                    vibration                DOUBLE PRECISION,
                                    speed                   DOUBLE PRECISION,
                                    rpm                     DOUBLE PRECISION,
                                    fuel_level              DOUBLE PRECISION,
                                    fuel_consumption        DOUBLE PRECISION,
                                    battery_voltage         DOUBLE PRECISION,
                                    brake_wear              DOUBLE PRECISION,

                                    PRIMARY KEY (time, vehicle_id)
);


-- ============================================================
-- 4. Convert to TimescaleDB hypertable
-- ============================================================

SELECT create_hypertable(
               'telemetry_readings',
               'time',
               chunk_time_interval => INTERVAL '1 day'
       );


-- ============================================================
-- 5. Index for vehicle telemetry history
-- ============================================================

CREATE INDEX idx_telemetry_readings_vehicle_time
    ON telemetry_readings (vehicle_id, time DESC);


-- ============================================================
-- 6. Compression
-- ============================================================

ALTER TABLE telemetry_readings SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'vehicle_id'
    );


SELECT add_compression_policy(
               'telemetry_readings',
               INTERVAL '7 days'
       );


-- ============================================================
-- 7. Retention
-- ============================================================

SELECT add_retention_policy(
               'telemetry_readings',
               INTERVAL '90 days'
       );


-- ============================================================
-- 8. Hourly continuous aggregate
-- ============================================================

CREATE MATERIALIZED VIEW telemetry_hourly
    WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 hour', time) AS bucket,
    vehicle_id,

    AVG(engine_temperature) AS avg_engine_temperature,
    AVG(oil_pressure)       AS avg_oil_pressure,
    AVG(vibration)          AS avg_vibration,
    AVG(speed)              AS avg_speed,
    AVG(rpm)                AS avg_rpm,
    AVG(fuel_consumption)   AS avg_fuel_consumption,
    AVG(battery_voltage)    AS avg_battery_voltage,
    AVG(brake_wear)         AS avg_brake_wear

FROM telemetry_readings

GROUP BY bucket, vehicle_id

    WITH NO DATA;


-- ============================================================
-- 9. Continuous aggregate refresh policy
-- ============================================================

SELECT add_continuous_aggregate_policy(
               'telemetry_hourly',
               start_offset      => INTERVAL '3 hours',
               end_offset        => INTERVAL '1 hour',
               schedule_interval => INTERVAL '1 hour'
       );