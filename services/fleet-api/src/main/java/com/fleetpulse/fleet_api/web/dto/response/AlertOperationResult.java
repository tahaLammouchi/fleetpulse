package com.fleetpulse.fleet_api.web.dto.response;

import com.fleetpulse.fleet_api.domain.enums.AlertOperation;

public record AlertOperationResult(
        AlertResponse alert,
        AlertOperation operation
) {}