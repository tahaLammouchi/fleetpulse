package com.fleetpulse.fleet_api.repository;

import com.fleetpulse.fleet_api.domain.entity.Intervention;
import com.fleetpulse.fleet_api.domain.enums.InterventionStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;

import java.util.List;
import java.util.UUID;

public interface InterventionRepository extends JpaRepository<Intervention, UUID>, JpaSpecificationExecutor<Intervention> {
    long countByVehicleId(UUID vehicleId);
    List<Intervention> findAllByAlertId(UUID alertId);
    List<Intervention> findByVehicleId(UUID id);
    long countByTechnicianIdAndStatusIn(UUID technicianId, List<InterventionStatus> statuses);

    @Query(value = "SELECT nextval('intervention_ref_seq')", nativeQuery = true)
    long nextInterventionRefSequence();
}