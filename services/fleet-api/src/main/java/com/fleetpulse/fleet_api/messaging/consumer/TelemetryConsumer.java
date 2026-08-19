package com.fleetpulse.fleet_api.messaging.consumer;

import com.fleetpulse.fleet_api.messaging.dto.TelemetryEventMessage;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

@Component
@RequiredArgsConstructor
@Slf4j
public class TelemetryConsumer {

    private final JdbcTemplate jdbcTemplate;

    @RabbitListener(queues = "${fleetpulse.rabbitmq.telemetry.write-queue}")
    public void onTelemetryEvent(TelemetryEventMessage message) {

        try {

            jdbcTemplate.update("""
                    INSERT INTO telemetry_readings (
                        time,
                        vehicle_id,
                        mileage,

                        ambient_temperature,
                        humidity,
                        atmospheric_pressure,
                        rain,
                        wind_speed,
                        road_condition,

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
                    VALUES (
                        ?, ?, ?,
                        ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                    """,

                    // Vehicle
                    message.timestamp(),
                    message.vehicleId(),
                    message.mileage(),

                    // Environment
                    message.environment().temperature(),
                    message.environment().humidity(),
                    message.environment().pressure(),
                    message.environment().rain(),
                    message.environment().windSpeed(),
                    message.environment().roadCondition(),

                    // Sensors
                    message.sensors().engineTemperature(),
                    message.sensors().oilLevel(),
                    message.sensors().oilPressure(),
                    message.sensors().vibration(),
                    message.sensors().speed(),
                    message.sensors().rpm(),
                    message.sensors().fuelLevel(),
                    message.sensors().fuelConsumption(),
                    message.sensors().batteryVoltage(),
                    message.sensors().brakeWear()
            );

        } catch (Exception e) {

            log.error(
                    "Échec de persistance de la télémétrie pour véhicule {}",
                    message.vehicleId(),
                    e
            );
            throw e;
        }
    }
}