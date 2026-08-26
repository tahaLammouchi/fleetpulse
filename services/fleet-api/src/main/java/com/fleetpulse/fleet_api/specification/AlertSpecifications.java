package com.fleetpulse.fleet_api.specification;

import com.fleetpulse.fleet_api.domain.entity.Alert;
import com.fleetpulse.fleet_api.domain.enums.AlertStatus;
import org.springframework.data.jpa.domain.Specification;

import java.util.List;
import java.util.UUID;

public class AlertSpecifications {

    public static Specification<Alert> statusIn(List<AlertStatus> statuses) {
        return (root, query, cb) -> statuses == null || statuses.isEmpty()
                ? null
                : root.get("status").in(statuses);
    }

    public static Specification<Alert> hasVehicle(UUID vehicleId) {
        return (root, query, cb) -> vehicleId == null
                ? null
                : cb.equal(root.get("vehicle").get("id"), vehicleId);
    }

    public static Specification<Alert> acknowledgedBy(String keycloakId) {
        return (root, query, cb) -> keycloakId == null
                ? null
                : cb.equal(root.get("acknowledgedBy").get("keycloakId"), keycloakId);
    }

    public static Specification<Alert> hasManagerId(UUID managerId) {
        return (root, query, cb) -> managerId == null
                ? null
                : cb.equal(root.get("vehicle").get("fleet").get("manager").get("id"), managerId);
    }

    public static Specification<Alert> hasFleetId(UUID fleetId) {
        return (root, query, cb) -> fleetId == null
                ? null
                : cb.equal(root.get("vehicle").get("fleet").get("id"), fleetId);
    }
}