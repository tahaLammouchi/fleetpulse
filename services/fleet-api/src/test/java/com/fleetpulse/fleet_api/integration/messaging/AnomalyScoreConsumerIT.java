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
class AnomalyScoreConsumerIT extends AbstractIntegrationTest {

    @Autowired
    private RabbitTemplate rabbitTemplate;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Test
    void shouldPersistAnomalyScoreFromQueue() {
        UUID vehicleId = UUID.randomUUID();
        Map<String, Object> payload = Map.of(
                "vehicle_id", vehicleId.toString(),
                "timestamp", "2026-07-13T10:32:01",
                "score", 0.87,
                "model_version", "v1"
        );

        rabbitTemplate.convertAndSend("anomaly.scores", "vehicle." + vehicleId, payload);

        Awaitility.await()
                .atMost(Duration.ofSeconds(5))
                .untilAsserted(() -> {
                    Integer count = jdbcTemplate.queryForObject(
                            "SELECT COUNT(*) FROM anomaly_scores WHERE vehicle_id = ?",
                            Integer.class, vehicleId
                    );
                    assertThat(count).isEqualTo(1);
                });
    }

    @Test
    void shouldRejectInvalidScoreOutOfRange() {
        UUID vehicleId = UUID.randomUUID();
        Map<String, Object> payload = Map.of(
                "vehicle_id", vehicleId.toString(),
                "timestamp", "2026-07-13T10:32:01",
                "score", 1.5,  // hors bornes [0,1]
                "model_version", "v1"
        );

        rabbitTemplate.convertAndSend("anomaly.scores", "vehicle." + vehicleId, payload);

        // Attendre que le message soit passé en DLQ plutôt qu'en base
        Awaitility.await()
                .atMost(Duration.ofSeconds(5))
                .untilAsserted(() -> {
                    Integer count = jdbcTemplate.queryForObject(
                            "SELECT COUNT(*) FROM anomaly_scores WHERE vehicle_id = ?",
                            Integer.class, vehicleId
                    );
                    assertThat(count).isEqualTo(0); // n'a jamais été inséré
                });
    }
}