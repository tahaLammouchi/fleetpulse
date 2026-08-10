package com.fleetpulse.fleet_api.integration.messaging;

import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import org.awaitility.Awaitility;
import org.junit.jupiter.api.Test;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;

import java.time.Duration;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
@ActiveProfiles("test")
class TelemetryConsumerIT extends AbstractIntegrationTest {

    @Autowired
    private RabbitTemplate rabbitTemplate;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Test
    void shouldPersistTelemetryEventFromQueue() {

        // --------------------------------------------------
        // Vehicle
        // --------------------------------------------------

        UUID vehicleId = UUID.randomUUID();

        // --------------------------------------------------
        // Environment
        // --------------------------------------------------

        Map<String, Object> environment = Map.of(
                "temperature", 25.5,
                "humidity", 60.0,
                "pressure", 1013.0,
                "rain", false,
                "wind_speed", 10.0,
                "road_condition", "DRY"
        );

        // --------------------------------------------------
        // Sensors
        // --------------------------------------------------

        Map<String, Object> sensors = Map.of(
                "engine_temperature", 90.0,
                "oil_level", 75.0,
                "oil_pressure", 3.5,
                "vibration", 2.1,
                "speed", 65.0,
                "rpm", 1820.0,
                "fuel_level", 70.0,
                "fuel_consumption", 9.5,
                "battery_voltage", 13.8,
                "brake_wear", 35.0
        );

        // --------------------------------------------------
        // Complete telemetry event
        // --------------------------------------------------

        Map<String, Object> payload = Map.of(
                "vehicle_id", vehicleId.toString(),
                "timestamp", "2026-07-13T10:32:00Z",
                "mileage", 45230.5,
                "environment", environment,
                "sensors", sensors
        );

        // --------------------------------------------------
        // Publish event
        // --------------------------------------------------

        rabbitTemplate.convertAndSend(
                "telemetry",
                "vehicle." + vehicleId,
                payload
        );

        // --------------------------------------------------
        // Wait for asynchronous consumer
        // --------------------------------------------------

        Awaitility.await()
                .atMost(Duration.ofSeconds(5))
                .untilAsserted(() -> {

                    Integer count = jdbcTemplate.queryForObject(
                            """
                            SELECT COUNT(*)
                            FROM telemetry_readings
                            WHERE vehicle_id = ?
                            """,
                            Integer.class,
                            vehicleId
                    );

                    assertThat(count).isEqualTo(1);
                });

        // --------------------------------------------------
        // Verify persisted values
        // --------------------------------------------------

        Map<String, Object> row = jdbcTemplate.queryForMap(
                """
                SELECT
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
                FROM telemetry_readings
                WHERE vehicle_id = ?
                """,
                vehicleId
        );

        assertThat(row.get("mileage")).isEqualTo(45230.5);

        assertThat(row.get("ambient_temperature"))
                .isEqualTo(25.5);

        assertThat(row.get("humidity"))
                .isEqualTo(60.0);

        assertThat(row.get("atmospheric_pressure"))
                .isEqualTo(1013.0);

        assertThat(row.get("rain"))
                .isEqualTo(false);

        assertThat(row.get("wind_speed"))
                .isEqualTo(10.0);

        assertThat(row.get("road_condition"))
                .isEqualTo("DRY");

        assertThat(row.get("engine_temperature"))
                .isEqualTo(90.0);

        assertThat(row.get("oil_level"))
                .isEqualTo(75.0);

        assertThat(row.get("oil_pressure"))
                .isEqualTo(3.5);

        assertThat(row.get("vibration"))
                .isEqualTo(2.1);

        assertThat(row.get("speed"))
                .isEqualTo(65.0);

        assertThat(row.get("rpm"))
                .isEqualTo(1820.0);

        assertThat(row.get("fuel_level"))
                .isEqualTo(70.0);

        assertThat(row.get("fuel_consumption"))
                .isEqualTo(9.5);

        assertThat(row.get("battery_voltage"))
                .isEqualTo(13.8);

        assertThat(row.get("brake_wear"))
                .isEqualTo(35.0);
    }
}