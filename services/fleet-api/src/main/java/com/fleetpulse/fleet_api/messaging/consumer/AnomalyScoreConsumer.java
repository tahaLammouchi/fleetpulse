package com.fleetpulse.fleet_api.messaging.consumer;

import com.fleetpulse.fleet_api.messaging.dto.AnomalyScoreEventMessage;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

@Component
@RequiredArgsConstructor
@Slf4j
public class AnomalyScoreConsumer {

    private final JdbcTemplate jdbcTemplate;

    @RabbitListener(queues = "${fleetpulse.rabbitmq.anomaly-scores.write-queue}")
    public void onAnomalyScoreEvent(AnomalyScoreEventMessage message) {
        validate(message);

        try {
            jdbcTemplate.update("""
                    INSERT INTO anomaly_scores (time, vehicle_id, score, model_version)
                    VALUES (?, ?, ?, ?)
                    """,
                    message.timestamp(),
                    message.vehicleId(),
                    message.score(),
                    message.modelVersion()
            );
        } catch (Exception e) {
            log.error("Échec de persistance du score d'anomalie pour véhicule {} (model={})",
                    message.vehicleId(), message.modelVersion(), e);
            throw e; // relance -> déclenche le retry, puis la DLQ après épuisement
        }
    }
    private void validate(AnomalyScoreEventMessage message) {
        if (message.vehicleId() == null) {
            throw new IllegalArgumentException("vehicle_id manquant dans le message anomaly_score");
        }
        if (message.timestamp() == null) {
            throw new IllegalArgumentException("timestamp manquant dans le message anomaly_score");
        }
        if (message.score() == null || message.score() < 0 || message.score() > 1) {
            throw new IllegalArgumentException(
                    "score invalide (doit être entre 0 et 1) pour véhicule " + message.vehicleId()
                            + ": " + message.score()
            );
        }
        if (message.modelVersion() == null || message.modelVersion().isBlank()) {
            throw new IllegalArgumentException(
                    "model_version manquant pour véhicule " + message.vehicleId()
            );
        }
    }
}