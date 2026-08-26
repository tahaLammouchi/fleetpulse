package com.fleetpulse.fleet_api.repository;

import com.fleetpulse.fleet_api.domain.entity.Alert;
import com.fleetpulse.fleet_api.domain.enums.AlertStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface AlertRepository extends JpaRepository<Alert, UUID>, JpaSpecificationExecutor<Alert> {
    long countByVehicleId(UUID vehicleId);
    Optional<Alert> findFirstByVehicleIdAndStatusInOrderByTriggeredAtDesc(
            UUID vehicleId, List<AlertStatus> statuses
    );
}