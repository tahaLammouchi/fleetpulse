package com.fleetpulse.fleet_api.integration.controller;

import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.entity.Fleet;
import com.fleetpulse.fleet_api.domain.entity.Intervention;
import com.fleetpulse.fleet_api.domain.entity.Vehicle;
import com.fleetpulse.fleet_api.domain.enums.*;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.integration.TestSecurityBeans;
import com.fleetpulse.fleet_api.repository.AppUserRepository;
import com.fleetpulse.fleet_api.repository.FleetRepository;
import com.fleetpulse.fleet_api.repository.InterventionRepository;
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
class InterventionControllerIT extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private FleetRepository fleetRepository;

    @Autowired
    private VehicleRepository vehicleRepository;

    @Autowired
    private AppUserRepository appUserRepository;

    @Autowired
    private InterventionRepository interventionRepository;

    @MockitoBean
    private CurrentUserResolver currentUserResolver;

    private WebTestClient webTestClient;

    private UUID vehicleId;
    private UUID interventionId;
    private UUID fleetId;
    private AppUser fleetManager;

    @BeforeEach
    void initWebTestClient() {
        webTestClient = MockMvcWebTestClient.bindTo(mockMvc).build();
    }

    @BeforeEach
    void setUp() {
        Fleet fleet = new Fleet();
        fleet.setName("Int Ctrl Fleet");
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

        Intervention intervention = new Intervention();
        intervention.setVehicle(vehicle);
        intervention.setStatus(InterventionStatus.OPEN);
        intervention.setOpenedAt(LocalDateTime.now());
        intervention = interventionRepository.saveAndFlush(intervention);
        interventionId = intervention.getId();

        fleetManager = new AppUser();
        fleetManager.setKeycloakId("fm-subject-int-001");
        fleetManager.setEmail("fm-int@test.com");
        fleetManager.setFullName("Intervention Fleet Manager");
        fleetManager.setRole(UserRole.FLEET_MANAGER);
        fleetManager.setStatus(UserStatus.ENABLED);
        fleetManager = appUserRepository.saveAndFlush(fleetManager);

        when(currentUserResolver.resolve(any())).thenReturn(fleetManager);
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldCreateIntervention() {
        webTestClient.post()
                .uri("/api/interventions")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"vehicleId\": \"" + vehicleId
                        + "\", \"description\": \"Engine check\", \"title\": \"Engine check\"}")
                .exchange()
                .expectStatus().isCreated()
                .expectBody()
                .jsonPath("$.id").isNotEmpty()
                .jsonPath("$.status").isEqualTo("OPEN")
                .jsonPath("$.title").isEqualTo("Engine check")
                .jsonPath("$.ref").isNotEmpty();
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldGetInterventions() {
        webTestClient.get()
                .uri("/api/interventions")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray();
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldFilterInterventionsByFleetId() {
        Fleet otherFleet = new Fleet();
        otherFleet.setName("Other Int Fleet");
        otherFleet = fleetRepository.saveAndFlush(otherFleet);

        Vehicle otherVehicle = new Vehicle();
        otherVehicle.setFleet(otherFleet);
        otherVehicle.setLicensePlate("TST-" + UUID.randomUUID().toString().substring(0, 8));
        otherVehicle.setVehicleType(VehicleType.TRUCK);
        otherVehicle.setStatus(VehicleStatus.MAINTENANCE);
        otherVehicle.setRegisteredAt(LocalDateTime.now());
        otherVehicle = vehicleRepository.saveAndFlush(otherVehicle);

        Intervention otherIntervention = new Intervention();
        otherIntervention.setVehicle(otherVehicle);
        otherIntervention.setStatus(InterventionStatus.OPEN);
        otherIntervention.setOpenedAt(LocalDateTime.now());
        interventionRepository.saveAndFlush(otherIntervention);

        webTestClient.get()
                .uri(uriBuilder -> uriBuilder.path("/api/interventions")
                        .queryParam("fleetId", fleetId.toString())
                        .build())
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(1)
                .jsonPath("$.content[0].id").isEqualTo(interventionId.toString());
    }

    @Test
    void shouldReturn401WhenUnauthenticated() {
        webTestClient.get()
                .uri("/api/interventions")
                .exchange()
                .expectStatus().isUnauthorized();
    }

    @Test
    @WithMockUser(roles = "TECHNICIAN")
    void shouldRejectTechnicianCreatingIntervention() {
        webTestClient.post()
                .uri("/api/interventions")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"vehicleId\": \"" + vehicleId + "\", \"description\": \"No access\"}")
                .exchange()
                .expectStatus().isForbidden();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldAllowAdminToRead() {
        webTestClient.get()
                .uri("/api/interventions")
                .exchange()
                .expectStatus().isOk();
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldGetMyFleetInterventions() {
        Fleet myFleet = new Fleet();
        myFleet.setName("My Int Fleet");
        myFleet.setManager(fleetManager);
        myFleet = fleetRepository.saveAndFlush(myFleet);

        Vehicle myVehicle = new Vehicle();
        myVehicle.setFleet(myFleet);
        myVehicle.setLicensePlate("MY-INT-001");
        myVehicle.setVehicleType(VehicleType.CAR);
        myVehicle.setStatus(VehicleStatus.MAINTENANCE);
        myVehicle.setRegisteredAt(LocalDateTime.now());
        myVehicle = vehicleRepository.saveAndFlush(myVehicle);

        Intervention myIntervention = new Intervention();
        myIntervention.setVehicle(myVehicle);
        myIntervention.setStatus(InterventionStatus.OPEN);
        myIntervention.setOpenedAt(LocalDateTime.now());
        interventionRepository.saveAndFlush(myIntervention);

        webTestClient.get()
                .uri("/api/interventions/my-fleet-interventions")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(1);
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldReturnEmptyPageWhenManagerHasNoInterventions() {
        AppUser emptyManager = new AppUser();
        emptyManager.setKeycloakId("kc-empty-int-mgr");
        emptyManager.setEmail("emptyint@test.com");
        emptyManager.setFullName("Empty Int Manager");
        emptyManager.setRole(UserRole.FLEET_MANAGER);
        emptyManager.setStatus(UserStatus.ENABLED);
        emptyManager = appUserRepository.saveAndFlush(emptyManager);
        when(currentUserResolver.resolve(any())).thenReturn(emptyManager);

        webTestClient.get()
                .uri("/api/interventions/my-fleet-interventions")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(0);
    }

    @Test
    @WithMockUser(roles = "TECHNICIAN")
    void shouldRejectTechnicianAccessingMyFleetInterventions() {
        webTestClient.get()
                .uri("/api/interventions/my-fleet-interventions")
                .exchange()
                .expectStatus().isForbidden();
    }
}
