-- ============================================================
-- V6__seed_telemetry_readings.sql
-- Seed realistic telemetry data
-- ============================================================

INSERT INTO telemetry_readings (
    time,
    vehicle_id,
    mileage,

    -- Environment
    ambient_temperature,
    humidity,
    atmospheric_pressure,
    rain,
    wind_speed,
    road_condition,

    -- Sensors
    engine_temperature,
    oil_level,
    oil_pressure,
    vibration,
    speed,
    rpm,
    fuel_level,
    fuel_consumption,
    battery_voltage,
    brake_wear
)
SELECT
    timestamp,
    v.id,

    -- Mileage
    ROUND((50000 + random() * 250000)::numeric, 0),

    -- ========================================================
    -- Environment
    -- ========================================================

    ROUND((20 + random() * 20)::numeric, 2),

    ROUND((40 + random() * 40)::numeric, 2),

    ROUND((1005 + random() * 20)::numeric, 2),

    random() < 0.15,

    ROUND((random() * 30)::numeric, 2),

    CASE
        WHEN random() < 0.15 THEN 'WET'
        WHEN random() < 0.05 THEN 'SLIPPERY'
        ELSE 'NORMAL'
        END,

    -- ========================================================
    -- Sensors
    -- ========================================================

    -- Engine temperature
    ROUND((85 + random() * 20)::numeric, 2),

    -- Oil level
    ROUND((60 + random() * 35)::numeric, 2),

    -- Oil pressure
    ROUND((3.0 + random() * 1.5)::numeric, 2),

    -- Vibration
    ROUND((1.0 + random() * 3.0)::numeric, 2),

    -- Speed
    ROUND((30 + random() * 70)::numeric, 2),

    -- RPM
    ROUND((1200 + random() * 1800)::numeric, 0),

    -- Fuel level
    ROUND((20 + random() * 80)::numeric, 2),

    -- Fuel consumption
    ROUND((6 + random() * 5)::numeric, 2),

    -- Battery voltage
    ROUND((13.2 + random() * 1.2)::numeric, 2),

    -- Brake wear
    ROUND((10 + random() * 70)::numeric, 2)

FROM vehicle v

         CROSS JOIN LATERAL (
    SELECT generate_series(
                       NOW() - INTERVAL '24 hours',
                       NOW(),
                       INTERVAL '10 minutes'
           ) AS timestamp
    ) t;