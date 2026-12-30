package com.fleetpulse.fleet_api.integration.repository;

import com.fleetpulse.fleet_api.domain.entity.Alert;
import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.entity.Fleet;
import com.fleetpulse.fleet_api.domain.entity.Vehicle;
import com.fleetpulse.fleet_api.domain.enums.*;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.repository.AlertRepository;
import com.fleetpulse.fleet_api.repository.AppUserRepository;
import com.fleetpulse.fleet_api.repository.FleetRepository;
import com.fleetpulse.fleet_api.repository.VehicleRepository;
import com.fleetpulse.fleet_api.specification.AlertSpecifications;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.test.context.ActiveProfiles;

import java.time.LocalDateTime;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.AssertionsForClassTypes.assertThatThrownBy;
import static org.junit.jupiter.api.Assertions.assertThrows;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@ActiveProfiles("test")
class AlertRepositoryIT extends AbstractIntegrationTest {

    @Autowired
    private AlertRepository alertRepository;

    @Autowired
    private VehicleRepository vehicleRepository;

    @Autowired
    private FleetRepository fleetRepository;

    @Autowired
    private AppUserRepository appUserRepository;

    @Autowired
    private EntityManager entityManager;

    @Test
    void shouldSaveAndFindAlert() {
        Vehicle vehicle = createVehicle();
        Alert alert = createAlert(vehicle, AlertStatus.NEW);

        assertThat(alert.getId()).isNotNull();
        assertThat(alert.getStatus()).isEqualTo(AlertStatus.NEW);
        assertThat(alert.getVehicle().getId()).isEqualTo(vehicle.getId());
    }

    @Test
    void shouldCountByVehicleId() {
        Vehicle vehicle = createVehicle();
        createAlert(vehicle, AlertStatus.NEW);
        createAlert(vehicle, AlertStatus.ACKNOWLEDGED);

        assertThat(alertRepository.countByVehicleId(vehicle.getId())).isEqualTo(2);
    }

    @Test
    void shouldUpdateAlertStatus() {
        Vehicle vehicle = createVehicle();
        Alert alert = createAlert(vehicle, AlertStatus.NEW);

        alert.setStatus(AlertStatus.ACKNOWLEDGED);
        alert.setAcknowledgedAt(LocalDateTime.now());
        alertRepository.saveAndFlush(alert);

        Alert updated = alertRepository.findById(alert.getId()).orElseThrow();
        assertThat(updated.getStatus()).isEqualTo(AlertStatus.ACKNOWLEDGED);
        assertThat(updated.getAcknowledgedAt()).isNotNull();
    }

    @Test
    void shouldResolveAlert() {
        Vehicle vehicle = createVehicle();
        Alert alert = createAlert(vehicle, AlertStatus.ACKNOWLEDGED);

        alert.setStatus(AlertStatus.RESOLVED);
        alert.setResolvedAt(LocalDateTime.now());
        alertRepository.saveAndFlush(alert);

        Alert resolved = alertRepository.findById(alert.getId()).orElseThrow();
        assertThat(resolved.getStatus()).isEqualTo(AlertStatus.RESOLVED);
    }

    @Test
    void shouldEnforceForeignKeyToVehicle() {
        Alert alert = new Alert();
        alert.setAnomalyScoreValue(0.9);
        alert.setModelVersion("v1.0");
        alert.setStatus(AlertStatus.NEW);
        alert.setTriggeredAt(LocalDateTime.now());

        assertThrows(DataIntegrityViolationException.class,
                () -> alertRepository.saveAndFlush(alert));
    }

    @Test
    void shouldNotDeleteVehicleWhenAlertsExist() {
        Vehicle vehicle = createVehicle();
        createAlert(vehicle, AlertStatus.NEW);

        assertThatThrownBy(() -> {
            entityManager.clear();
            vehicleRepository.delete(vehicle);
            vehicleRepository.flush();
        }).isInstanceOf(DataIntegrityViolationException.class);
    }

    @Test
    void shouldFilterAlertsByManagerId() {
        AppUser manager1 = createManager("kc-mgr-a1", "mgra1@test.com");
        AppUser manager2 = createManager("kc-mgr-a2", "mgra2@test.com");

        Fleet fleet1 = createFleet();
        fleet1.setManager(manager1);
        fleetRepository.saveAndFlush(fleet1);

        Fleet fleet2 = createFleet();
        fleet2.setManager(manager2);
        fleetRepository.saveAndFlush(fleet2);

        Vehicle vehicle1 = createVehicleInFleet(fleet1);
        Vehicle vehicle2 = createVehicleInFleet(fleet2);

        createAlert(vehicle1, AlertStatus.NEW);
        createAlert(vehicle1, AlertStatus.ACKNOWLEDGED);
        createAlert(vehicle2, AlertStatus.NEW);

        Specification<Alert> spec = AlertSpecifications.hasManagerId(manager1.getId());
        var results = alertRepository.findAll(spec, PageRequest.of(0, 10));

        assertThat(results.getTotalElements()).isEqualTo(2);
    }

    @Test
    void shouldGenerateMonotonicAlertRefSequence() {
        long first = alertRepository.nextAlertRefSequence();
        long second = alertRepository.nextAlertRefSequence();

        assertThat(second).isGreaterThan(first);
    }

    @Test
    void shouldPersistAlertTitleAndRef() {
        Vehicle vehicle = createVehicle();
        Alert alert = createAlert(vehicle, AlertStatus.NEW);
        alert.setTitle("High temperature");
        alert.setRef("#ALT-0000-P0001");
        alertRepository.saveAndFlush(alert);

        Alert reloaded = alertRepository.findById(alert.getId()).orElseThrow();
        assertThat(reloaded.getTitle()).isEqualTo("High temperature");
        assertThat(reloaded.getRef()).isEqualTo("#ALT-0000-P0001");
    }

    @Test
    void shouldRejectDuplicateNonNullAlertRef() {
        Vehicle vehicle = createVehicle();
        Alert first = createAlert(vehicle, AlertStatus.NEW);
        first.setRef("#ALT-9999-P9999");
        alertRepository.saveAndFlush(first);

        Alert second = new Alert();
        second.setVehicle(vehicle);
        second.setAnomalyScoreValue(0.6);
        second.setModelVersion("v1.0");
        second.setStatus(AlertStatus.NEW);
        second.setTriggeredAt(LocalDateTime.now());
        second.setRef("#ALT-9999-P9999");

        assertThrows(DataIntegrityViolationException.class,
                () -> alertRepository.saveAndFlush(second));
    }

    @Test
    void shouldAllowMultipleNullAlertRefs() {
        Vehicle vehicle = createVehicle();
        createAlert(vehicle, AlertStatus.NEW);
        createAlert(vehicle, AlertStatus.ACKNOWLEDGED);

        assertThat(alertRepository.countByVehicleId(vehicle.getId())).isEqualTo(2);
    }

    private AppUser createManager(String keycloakId, String email) {
        AppUser user = new AppUser();
        user.setKeycloakId(keycloakId);
        user.setEmail(email);
        user.setFullName("Manager " + keycloakId);
        user.setRole(UserRole.FLEET_MANAGER);
        user.setStatus(UserStatus.ENABLED);
        return appUserRepository.saveAndFlush(user);
    }

    private Fleet createFleet() {
        Fleet fleet = new Fleet();
        fleet.setName("Alert Fleet");
        return fleetRepository.saveAndFlush(fleet);
    }

    private Vehicle createVehicle() {
        Fleet fleet = createFleet();
        return createVehicleInFleet(fleet);
    }

    private Vehicle createVehicleInFleet(Fleet fleet) {
        Vehicle vehicle = new Vehicle();
        vehicle.setFleet(fleet);
        vehicle.setLicensePlate("TST-" + UUID.randomUUID().toString().substring(0, 8));
        vehicle.setVehicleType(VehicleType.CAR);
        vehicle.setStatus(VehicleStatus.ACTIVE);
        vehicle.setRegisteredAt(LocalDateTime.now());
        return vehicleRepository.saveAndFlush(vehicle);
    }

    private Alert createAlert(Vehicle vehicle, AlertStatus status) {
        Alert alert = new Alert();
        alert.setVehicle(vehicle);
        alert.setAnomalyScoreValue(0.75);
        alert.setModelVersion("v1.0");
        alert.setStatus(status);
        alert.setTriggeredAt(LocalDateTime.now());
        return alertRepository.saveAndFlush(alert);
    }
}