package com.fleetpulse.fleet_api.integration.controller;

import com.fleetpulse.fleet_api.domain.entity.*;
import com.fleetpulse.fleet_api.domain.enums.*;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.integration.TestSecurityBeans;
import com.fleetpulse.fleet_api.repository.*;
import com.fleetpulse.fleet_api.security.CurrentUserResolver;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.reactive.server.WebTestClient;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.client.MockMvcWebTestClient;

import java.time.LocalDateTime;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;

@AutoConfigureMockMvc
@SpringBootTest
@ActiveProfiles("test")
@Import(TestSecurityBeans.class)
class NotificationHistoryControllerIT extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private FleetRepository fleetRepository;

    @Autowired
    private VehicleRepository vehicleRepository;

    @Autowired
    private AppUserRepository appUserRepository;

    @Autowired
    private AlertRepository alertRepository;

    @Autowired
    private NotificationHistoryRepository notificationHistoryRepository;

    @MockitoBean
    private CurrentUserResolver currentUserResolver;

    private WebTestClient webTestClient;

    private AppUser fleetManager;

    @BeforeEach
    void initWebTestClient() {
        webTestClient = MockMvcWebTestClient.bindTo(mockMvc).build();
    }

    @BeforeEach
    void setUp() {
        fleetManager = new AppUser();
        fleetManager.setKeycloakId("fm-subject-nh-001");
        fleetManager.setEmail("fm-nh@test.com");
        fleetManager.setFullName("Notification Fleet Manager");
        fleetManager.setRole(UserRole.FLEET_MANAGER);
        fleetManager.setStatus(UserStatus.ENABLED);
        fleetManager = appUserRepository.saveAndFlush(fleetManager);

        when(currentUserResolver.resolve(any())).thenReturn(fleetManager);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldListNotificationHistory() {
        webTestClient.get()
                .uri("/api/notifications-history")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldFilterNotificationHistoryByFleetId() {
        Fleet myFleet = new Fleet();
        myFleet.setName("NH Filter Fleet");
        myFleet = fleetRepository.saveAndFlush(myFleet);
        UUID targetFleetId = myFleet.getId();

        Vehicle myVehicle = new Vehicle();
        myVehicle.setFleet(myFleet);
        myVehicle.setLicensePlate("NH-FLT-001");
        myVehicle.setVehicleType(VehicleType.CAR);
        myVehicle.setStatus(VehicleStatus.ACTIVE);
        myVehicle.setRegisteredAt(LocalDateTime.now());
        myVehicle = vehicleRepository.saveAndFlush(myVehicle);

        Alert myAlert = new Alert();
        myAlert.setVehicle(myVehicle);
        myAlert.setAnomalyScoreValue(0.85);
        myAlert.setModelVersion("v1.0");
        myAlert.setStatus(AlertStatus.NEW);
        myAlert.setTriggeredAt(LocalDateTime.now());
        myAlert = alertRepository.saveAndFlush(myAlert);

        NotificationHistory nh = new NotificationHistory();
        nh.setAlert(myAlert);
        nh.setSentTo("tech@test.com");
        nh.setChannel(NotificationChannel.EMAIL);
        nh.setStatus(NotificationStatus.SENT);
        nh.setSentAt(LocalDateTime.now());
        notificationHistoryRepository.saveAndFlush(nh);

        webTestClient.get()
                .uri(uriBuilder -> uriBuilder.path("/api/notifications-history")
                        .queryParam("fleetId", targetFleetId.toString())
                        .build())
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(1);
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldGetMyFleetNotifications() {
        Fleet myFleet = new Fleet();
        myFleet.setName("My NH Fleet");
        myFleet.setManager(fleetManager);
        myFleet = fleetRepository.saveAndFlush(myFleet);

        Vehicle myVehicle = new Vehicle();
        myVehicle.setFleet(myFleet);
        myVehicle.setLicensePlate("MY-NH-001");
        myVehicle.setVehicleType(VehicleType.CAR);
        myVehicle.setStatus(VehicleStatus.ACTIVE);
        myVehicle.setRegisteredAt(LocalDateTime.now());
        myVehicle = vehicleRepository.saveAndFlush(myVehicle);

        Alert myAlert = new Alert();
        myAlert.setVehicle(myVehicle);
        myAlert.setAnomalyScoreValue(0.85);
        myAlert.setModelVersion("v1.0");
        myAlert.setStatus(AlertStatus.NEW);
        myAlert.setTriggeredAt(LocalDateTime.now());
        myAlert = alertRepository.saveAndFlush(myAlert);

        NotificationHistory nh = new NotificationHistory();
        nh.setAlert(myAlert);
        nh.setSentTo("tech@test.com");
        nh.setChannel(NotificationChannel.EMAIL);
        nh.setStatus(NotificationStatus.SENT);
        nh.setSentAt(LocalDateTime.now());
        notificationHistoryRepository.saveAndFlush(nh);

        webTestClient.get()
                .uri("/api/notifications-history/my-fleet-notifications")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(1);
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldReturnEmptyPageWhenManagerHasNoNotifications() {
        AppUser emptyManager = new AppUser();
        emptyManager.setKeycloakId("kc-empty-nh-mgr");
        emptyManager.setEmail("emptynh@test.com");
        emptyManager.setFullName("Empty NH Manager");
        emptyManager.setRole(UserRole.FLEET_MANAGER);
        emptyManager.setStatus(UserStatus.ENABLED);
        emptyManager = appUserRepository.saveAndFlush(emptyManager);
        when(currentUserResolver.resolve(any())).thenReturn(emptyManager);

        webTestClient.get()
                .uri("/api/notifications-history/my-fleet-notifications")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(0);
    }

    @Test
    @WithMockUser(roles = "TECHNICIAN")
    void shouldRejectTechnicianAccessingMyFleetNotifications() {
        webTestClient.get()
                .uri("/api/notifications-history/my-fleet-notifications")
                .exchange()
                .expectStatus().isForbidden();
    }
}
