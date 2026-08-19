package com.fleetpulse.fleet_api.messaging.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.time.LocalDateTime;
import java.util.UUID;

public record AnomalyScoreEventMessage(
        @JsonProperty("vehicle_id") UUID vehicleId,
        @JsonProperty("timestamp") LocalDateTime timestamp,
        @JsonProperty("score") Double score,
        @JsonProperty("model_version") String modelVersion
) {}