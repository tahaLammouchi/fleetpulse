package com.fleetpulse.fleet_api.messaging.dto;

import java.time.OffsetDateTime;
import java.util.UUID;

public record TelemetryEventMessage(
        UUID vehicleId,
        OffsetDateTime timestamp,
        Double mileage,
        EnvironmentMessage environment,
        SensorsMessage sensors,
        String anomalyType
) {

    public record EnvironmentMessage(
            Double temperature,
            Double humidity,
            Double pressure,
            Boolean rain,
            Double windSpeed,
            String roadCondition
    ) {}

    public record SensorsMessage(
            Double engineTemperature,
            Double oilLevel,
            Double oilPressure,
            Double vibration,
            Double speed,
            Double rpm,
            Double fuelLevel,
            Double fuelConsumption,
            Double batteryVoltage,
            Double brakeWear
    ) {}
}