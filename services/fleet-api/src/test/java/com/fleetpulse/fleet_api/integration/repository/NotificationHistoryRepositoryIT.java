package com.fleetpulse.fleet_api.integration.repository;

import com.fleetpulse.fleet_api.domain.entity.*;
import com.fleetpulse.fleet_api.domain.enums.*;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.repository.*;
import com.fleetpulse.fleet_api.specification.NotificationHistorySpecifications;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.test.context.ActiveProfiles;

import java.time.LocalDateTime;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@ActiveProfiles("test")
class NotificationHistoryRepositoryIT extends AbstractIntegrationTest {

    @Autowired
    private NotificationHistoryRepository notificationHistoryRepository;

    @Autowired
    private AlertRepository alertRepository;

    @Autowired
    private VehicleRepository vehicleRepository;

    @Autowired
    private FleetRepository fleetRepository;

    @Autowired
    private AppUserRepository appUserRepository;

    @Test
    void shouldSaveAndFindNotificationHistory() {
        Alert alert = createAlert();
        NotificationHistory nh = createNotificationHistory(alert, "admin@test.com");

        assertThat(nh.getId()).isNotNull();
        assertThat(nh.getAlert().getId()).isEqualTo(alert.getId());
        assertThat(nh.getSentTo()).isEqualTo("admin@test.com");
        assertThat(nh.getStatus()).isEqualTo(NotificationStatus.SENT);
    }

    @Test
    void shouldFilterNotificationsByManagerId() {
        AppUser manager1 = createManager("kc-mgr-n1", "mgrn1@test.com");
        AppUser manager2 = createManager("kc-mgr-n2", "mgrn2@test.com");

        Fleet fleet1 = createFleet();
        fleet1.setManager(manager1);
        fleetRepository.saveAndFlush(fleet1);

        Fleet fleet2 = createFleet();
        fleet2.setManager(manager2);
        fleetRepository.saveAndFlush(fleet2);

        Vehicle vehicle1 = createVehicleInFleet(fleet1);
        Vehicle vehicle2 = createVehicleInFleet(fleet2);

        Alert alert1 = createAlertForVehicle(vehicle1);
        Alert alert2 = createAlertForVehicle(vehicle2);

        createNotificationHistory(alert1, "tech1@test.com");
        createNotificationHistory(alert1, "fm1@test.com");
        createNotificationHistory(alert2, "tech2@test.com");

        Specification<NotificationHistory> spec = NotificationHistorySpecifications.hasManagerId(manager1.getId());
        var results = notificationHistoryRepository.findAll(spec, PageRequest.of(0, 10));

        assertThat(results.getTotalElements()).isEqualTo(2);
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
        fleet.setName("NH Fleet " + UUID.randomUUID().toString().substring(0, 4));
        return fleetRepository.saveAndFlush(fleet);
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

    private Alert createAlert() {
        Fleet fleet = createFleet();
        Vehicle vehicle = createVehicleInFleet(fleet);
        return createAlertForVehicle(vehicle);
    }

    private Alert createAlertForVehicle(Vehicle vehicle) {
        Alert alert = new Alert();
        alert.setVehicle(vehicle);
        alert.setAnomalyScoreValue(0.8);
        alert.setModelVersion("v1.0");
        alert.setStatus(AlertStatus.NEW);
        alert.setTriggeredAt(LocalDateTime.now());
        return alertRepository.saveAndFlush(alert);
    }

    private NotificationHistory createNotificationHistory(Alert alert, String sentTo) {
        NotificationHistory nh = new NotificationHistory();
        nh.setAlert(alert);
        nh.setSentTo(sentTo);
        nh.setChannel(NotificationChannel.EMAIL);
        nh.setStatus(NotificationStatus.SENT);
        nh.setSentAt(LocalDateTime.now());
        return notificationHistoryRepository.saveAndFlush(nh);
    }
}
