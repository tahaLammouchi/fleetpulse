package com.fleetpulse.fleet_api.integration.controller;

import com.fleetpulse.fleet_api.domain.entity.Alert;
import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.entity.Fleet;
import com.fleetpulse.fleet_api.domain.entity.Vehicle;
import com.fleetpulse.fleet_api.domain.enums.*;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.integration.TestSecurityBeans;
import com.fleetpulse.fleet_api.repository.AlertRepository;
import com.fleetpulse.fleet_api.repository.AppUserRepository;
import com.fleetpulse.fleet_api.repository.FleetRepository;
import com.fleetpulse.fleet_api.repository.VehicleRepository;
import com.fleetpulse.fleet_api.security.CurrentUserResolver;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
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
class AlertControllerIT extends AbstractIntegrationTest {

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

    @MockitoBean
    private CurrentUserResolver currentUserResolver;

    private WebTestClient webTestClient;

    private UUID alertId;
    private UUID vehicleId;
    private UUID fleetId;
    private AppUser fleetManager;

    @BeforeEach
    void initWebTestClient() {
        webTestClient = MockMvcWebTestClient.bindTo(mockMvc).build();
    }

    @BeforeEach
    void setUp() {
        Fleet fleet = new Fleet();
        fleet.setName("Alert Ctrl Fleet");
        fleet = fleetRepository.saveAndFlush(fleet);
        fleetId = fleet.getId();

        Vehicle vehicle = new Vehicle();
        vehicle.setFleet(fleet);
        vehicle.setLicensePlate("TST-" + UUID.randomUUID().toString().substring(0, 8));
        vehicle.setVehicleType(VehicleType.CAR);
        vehicle.setStatus(VehicleStatus.ACTIVE);
        vehicle.setRegisteredAt(LocalDateTime.now());
        vehicle = vehicleRepository.saveAndFlush(vehicle);
        vehicleId = vehicle.getId();

        fleetManager = new AppUser();
        fleetManager.setKeycloakId("fm-subject-001");
        fleetManager.setEmail("fm@test.com");
        fleetManager.setFullName("Fleet Manager");
        fleetManager.setRole(UserRole.FLEET_MANAGER);
        fleetManager.setStatus(UserStatus.ENABLED);
        fleetManager = appUserRepository.saveAndFlush(fleetManager);

        when(currentUserResolver.resolve(any())).thenReturn(fleetManager);

        Alert alert = new Alert();
        alert.setVehicle(vehicle);
        alert.setAnomalyScoreValue(0.88);
        alert.setModelVersion("v1.0");
        alert.setStatus(AlertStatus.ACKNOWLEDGED);
        alert.setAcknowledgedAt(LocalDateTime.now());
        alert.setTriggeredAt(LocalDateTime.now());
        alert = alertRepository.saveAndFlush(alert);
        alertId = alert.getId();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldListAlerts() {
        webTestClient.get()
                .uri("/api/alerts")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldFilterAlertsByFleetId() {
        Fleet otherFleet = new Fleet();
        otherFleet.setName("Other Alert Fleet");
        otherFleet = fleetRepository.saveAndFlush(otherFleet);

        Vehicle otherVehicle = new Vehicle();
        otherVehicle.setFleet(otherFleet);
        otherVehicle.setLicensePlate("TST-" + UUID.randomUUID().toString().substring(0, 8));
        otherVehicle.setVehicleType(VehicleType.TRUCK);
        otherVehicle.setStatus(VehicleStatus.ACTIVE);
        otherVehicle.setRegisteredAt(LocalDateTime.now());
        otherVehicle = vehicleRepository.saveAndFlush(otherVehicle);

        Alert otherAlert = new Alert();
        otherAlert.setVehicle(otherVehicle);
        otherAlert.setAnomalyScoreValue(0.77);
        otherAlert.setModelVersion("v1.0");
        otherAlert.setStatus(AlertStatus.NEW);
        otherAlert.setTriggeredAt(LocalDateTime.now());
        alertRepository.saveAndFlush(otherAlert);

        webTestClient.get()
                .uri(uriBuilder -> uriBuilder.path("/api/alerts")
                        .queryParam("fleetId", fleetId.toString())
                        .build())
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(1)
                .jsonPath("$.content[0].id").isEqualTo(alertId.toString());
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldGetAlertById() {
        webTestClient.get()
                .uri("/api/alerts/{id}", alertId)
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.id").isEqualTo(alertId.toString());
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldCreateInterventionFromAlert() {
        webTestClient.post()
                .uri("/api/alerts/{alertId}/interventions", alertId)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"description\": \"Investigate anomaly\"}")
                .exchange()
                .expectStatus().isCreated()
                .expectBody()
                .jsonPath("$.id").isNotEmpty();
    }

    @Test
    @WithMockUser(roles = "ALERTING_SERVICE")
    void shouldCreateAlertWithGeneratedRefAndTitle() {
        Vehicle freshVehicle = new Vehicle();
        freshVehicle.setFleet(fleetRepository.findById(fleetId).orElseThrow());
        freshVehicle.setLicensePlate("ALT-" + UUID.randomUUID().toString().substring(0, 8));
        freshVehicle.setVehicleType(VehicleType.CAR);
        freshVehicle.setStatus(VehicleStatus.ACTIVE);
        freshVehicle.setRegisteredAt(LocalDateTime.now());
        freshVehicle = vehicleRepository.saveAndFlush(freshVehicle);

        webTestClient.post()
                .uri("/api/alerts")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("""
                        {"vehicleId": "%s", "anomalyScoreValue": 0.91,
                         "modelVersion": "v1.0", "triggeredAt": "2026-01-01T10:00:00",
                         "title": "Oil pressure drop"}
                        """.formatted(freshVehicle.getId()))
                .exchange()
                .expectStatus().isCreated()
                .expectBody()
                .jsonPath("$.title").isEqualTo("Oil pressure drop")
                .jsonPath("$.ref").isNotEmpty()
                .jsonPath("$.status").isEqualTo("NEW");
    }

    @Test
    void shouldReturn401WhenUnauthenticated() {
        webTestClient.get()
                .uri("/api/alerts")
                .exchange()
                .expectStatus().isUnauthorized();
    }

    @Test
    @WithMockUser(roles = "TECHNICIAN")
    void shouldRejectTechnicianListingAlerts() {
        webTestClient.get()
                .uri("/api/alerts")
                .exchange()
                .expectStatus().isForbidden();
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldGetMyFleetAlerts() {
        Fleet myFleet = new Fleet();
        myFleet.setName("My Alert Fleet");
        myFleet.setManager(fleetManager);
        myFleet = fleetRepository.saveAndFlush(myFleet);

        Vehicle myVehicle = new Vehicle();
        myVehicle.setFleet(myFleet);
        myVehicle.setLicensePlate("MY-ALT-001");
        myVehicle.setVehicleType(VehicleType.CAR);
        myVehicle.setStatus(VehicleStatus.ACTIVE);
        myVehicle.setRegisteredAt(LocalDateTime.now());
        myVehicle = vehicleRepository.saveAndFlush(myVehicle);

        Alert myAlert = new Alert();
        myAlert.setVehicle(myVehicle);
        myAlert.setAnomalyScoreValue(0.9);
        myAlert.setModelVersion("v1.0");
        myAlert.setStatus(AlertStatus.NEW);
        myAlert.setTriggeredAt(LocalDateTime.now());
        alertRepository.saveAndFlush(myAlert);

        webTestClient.get()
                .uri("/api/alerts/my-fleet-alerts")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(1);
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldReturnEmptyPageWhenManagerHasNoAlerts() {
        AppUser emptyManager = new AppUser();
        emptyManager.setKeycloakId("kc-empty-alert-mgr");
        emptyManager.setEmail("emptyalert@test.com");
        emptyManager.setFullName("Empty Alert Manager");
        emptyManager.setRole(UserRole.FLEET_MANAGER);
        emptyManager.setStatus(UserStatus.ENABLED);
        emptyManager = appUserRepository.saveAndFlush(emptyManager);
        when(currentUserResolver.resolve(any())).thenReturn(emptyManager);

        webTestClient.get()
                .uri("/api/alerts/my-fleet-alerts")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(0);
    }

    @Test
    @WithMockUser(roles = "TECHNICIAN")
    void shouldRejectTechnicianAccessingMyFleetAlerts() {
        webTestClient.get()
                .uri("/api/alerts/my-fleet-alerts")
                .exchange()
                .expectStatus().isForbidden();
    }
}