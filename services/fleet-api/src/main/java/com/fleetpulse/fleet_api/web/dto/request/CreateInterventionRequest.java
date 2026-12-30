package com.fleetpulse.fleet_api.web.dto.request;

import java.util.UUID;

public record CreateInterventionRequest(
        UUID vehicleId,
        UUID technicianId,
        String description,
        String title
) {}