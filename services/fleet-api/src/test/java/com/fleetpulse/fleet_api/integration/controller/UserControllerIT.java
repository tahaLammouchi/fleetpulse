package com.fleetpulse.fleet_api.integration.controller;

import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.entity.Fleet;
import com.fleetpulse.fleet_api.domain.entity.Intervention;
import com.fleetpulse.fleet_api.domain.entity.Vehicle;
import com.fleetpulse.fleet_api.domain.enums.InterventionStatus;
import com.fleetpulse.fleet_api.domain.enums.UserRole;
import com.fleetpulse.fleet_api.domain.enums.UserStatus;
import com.fleetpulse.fleet_api.domain.enums.VehicleStatus;
import com.fleetpulse.fleet_api.domain.enums.VehicleType;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.integration.TestSecurityBeans;
import com.fleetpulse.fleet_api.repository.AppUserRepository;
import com.fleetpulse.fleet_api.repository.FleetRepository;
import com.fleetpulse.fleet_api.repository.InterventionRepository;
import com.fleetpulse.fleet_api.repository.VehicleRepository;
import com.fleetpulse.fleet_api.security.CurrentUserResolver;
import com.fleetpulse.fleet_api.service.KeycloakUserProvisioningService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.reactive.server.WebTestClient;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.client.MockMvcWebTestClient;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@AutoConfigureMockMvc
@SpringBootTest
@ActiveProfiles("test")
@Import(TestSecurityBeans.class)
class UserControllerIT extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private AppUserRepository appUserRepository;

    @Autowired
    private FleetRepository fleetRepository;

    @Autowired
    private InterventionRepository interventionRepository;

    @Autowired
    private VehicleRepository vehicleRepository;

    @MockitoBean
    private KeycloakUserProvisioningService keycloakService;

    @MockitoBean
    private CurrentUserResolver currentUserResolver;

    private WebTestClient webTestClient;

    @BeforeEach
    void initWebTestClient() {
        webTestClient = MockMvcWebTestClient.bindTo(mockMvc).build();
    }

    @BeforeEach
    void setUp() {
        when(currentUserResolver.resolve(any())).thenReturn(null);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldCreateUserWithOptionalProfileFields() {
        when(keycloakService.createUser(anyString(), anyString(), anyString())).thenReturn("kc-new-1");

        webTestClient.post()
                .uri("/api/users")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("""
                        {"fullName": "New Manager", "email": "new-mgr@test.com",
                         "role": "FLEET_MANAGER", "phoneNumber": "+33612345678",
                         "dateOfBirth": "1985-04-12"}
                        """)
                .exchange()
                .expectStatus().isCreated()
                .expectBody()
                .jsonPath("$.email").isEqualTo("new-mgr@test.com")
                .jsonPath("$.phoneNumber").isEqualTo("+33612345678")
                .jsonPath("$.dateOfBirth").isEqualTo("1985-04-12");

        AppUser saved = appUserRepository.findByKeycloakId("kc-new-1").orElseThrow();
        assertThat(saved.getPhoneNumber()).isEqualTo("+33612345678");
        assertThat(saved.getDateOfBirth()).isEqualTo(LocalDate.of(1985, 4, 12));
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldReturn409WhenDemotingLastActiveAdmin() {
        AppUser admin = createUser("kc-admin-last", "admin-last@test.com", UserRole.ADMIN);

        patchRole(admin.getId(), UserRole.TECHNICIAN)
                .expectStatus().isEqualTo(HttpStatus.CONFLICT)
                .expectBody()
                .jsonPath("$.error").isEqualTo("Impossible de rétrograder le dernier administrateur actif.");

        verify(keycloakService, never()).updateUserRole(anyString(), any());
        assertThat(appUserRepository.findById(admin.getId()).orElseThrow().getRole())
                .isEqualTo(UserRole.ADMIN);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldReturn200WhenDemotingAdminWhileAnotherActiveAdminExists() {
        AppUser admin = createUser("kc-admin-1", "admin1@test.com", UserRole.ADMIN);
        createUser("kc-admin-2", "admin2@test.com", UserRole.ADMIN);

        patchRole(admin.getId(), UserRole.TECHNICIAN)
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.role").isEqualTo("TECHNICIAN");

        verify(keycloakService).updateUserRole(eq(admin.getKeycloakId()), eq(UserRole.TECHNICIAN));
        assertThat(appUserRepository.findById(admin.getId()).orElseThrow().getRole())
                .isEqualTo(UserRole.TECHNICIAN);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldReturn200WhenChangingRoleOfFleetManagerWithNoFleets() {
        AppUser manager = createUser("kc-fm-0", "fm-nofleet@test.com", UserRole.FLEET_MANAGER);

        patchRole(manager.getId(), UserRole.TECHNICIAN)
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.role").isEqualTo("TECHNICIAN");

        verify(keycloakService).updateUserRole(eq(manager.getKeycloakId()), eq(UserRole.TECHNICIAN));
        assertThat(appUserRepository.findById(manager.getId()).orElseThrow().getRole())
                .isEqualTo(UserRole.TECHNICIAN);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldReturn409WhenChangingRoleOfFleetManagerManagingFleets() {
        AppUser manager = createUser("kc-fm-1", "fm-fleet@test.com", UserRole.FLEET_MANAGER);
        Fleet fleet = new Fleet();
        fleet.setName("Managed Fleet");
        fleet.setManager(manager);
        fleetRepository.saveAndFlush(fleet);

        patchRole(manager.getId(), UserRole.TECHNICIAN)
                .expectStatus().isEqualTo(HttpStatus.CONFLICT)
                .expectBody()
                .jsonPath("$.error").isEqualTo(
                        "Impossible de changer le rôle : 1 flotte(s) encore gérée(s) par cet utilisateur. "
                                + "Réassignez-les d'abord à un autre manager.");

        verify(keycloakService, never()).updateUserRole(anyString(), any());
        assertThat(appUserRepository.findById(manager.getId()).orElseThrow().getRole())
                .isEqualTo(UserRole.FLEET_MANAGER);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldReturn200WhenChangingRoleOfTechnicianWithOnlyClosedInterventions() {
        AppUser technician = createUser("kc-tech-closed", "tech-closed@test.com", UserRole.TECHNICIAN);
        createIntervention(createVehicle(), technician, InterventionStatus.CLOSED);

        patchRole(technician.getId(), UserRole.FLEET_MANAGER)
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.role").isEqualTo("FLEET_MANAGER");

        verify(keycloakService).updateUserRole(eq(technician.getKeycloakId()), eq(UserRole.FLEET_MANAGER));
        assertThat(appUserRepository.findById(technician.getId()).orElseThrow().getRole())
                .isEqualTo(UserRole.FLEET_MANAGER);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldReturn409WhenChangingRoleOfTechnicianWithActiveIntervention() {
        AppUser technician = createUser("kc-tech-open", "tech-open@test.com", UserRole.TECHNICIAN);
        createIntervention(createVehicle(), technician, InterventionStatus.OPEN);

        patchRole(technician.getId(), UserRole.FLEET_MANAGER)
                .expectStatus().isEqualTo(HttpStatus.CONFLICT)
                .expectBody()
                .jsonPath("$.error").isEqualTo(
                        "Impossible de changer le rôle : 1 intervention(s) active(s) assignée(s). "
                                + "Réassignez-les d'abord ou attendez leur clôture.");

        verify(keycloakService, never()).updateUserRole(anyString(), any());
        assertThat(appUserRepository.findById(technician.getId()).orElseThrow().getRole())
                .isEqualTo(UserRole.TECHNICIAN);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldReturn200AndNotCallKeycloakWhenRoleIsUnchanged() {
        AppUser technician = createUser("kc-tech-same", "tech-same@test.com", UserRole.TECHNICIAN);

        patchRole(technician.getId(), UserRole.TECHNICIAN)
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.role").isEqualTo("TECHNICIAN");

        verify(keycloakService, never()).updateUserRole(anyString(), any());
        assertThat(appUserRepository.findById(technician.getId()).orElseThrow().getRole())
                .isEqualTo(UserRole.TECHNICIAN);
    }

    private org.springframework.test.web.reactive.server.WebTestClient.ResponseSpec patchRole(UUID id, UserRole role) {
        return webTestClient.patch()
                .uri("/api/users/" + id + "/role")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"role\": \"" + role + "\"}")
                .exchange();
    }

    private AppUser createUser(String keycloakId, String email, UserRole role) {
        AppUser user = new AppUser();
        user.setKeycloakId(keycloakId);
        user.setEmail(email);
        user.setFullName("User " + keycloakId);
        user.setRole(role);
        user.setStatus(UserStatus.ENABLED);
        return appUserRepository.saveAndFlush(user);
    }

    private Vehicle createVehicle() {
        Fleet fleet = new Fleet();
        fleet.setName("User IT Fleet");
        fleet = fleetRepository.saveAndFlush(fleet);

        Vehicle vehicle = new Vehicle();
        vehicle.setFleet(fleet);
        vehicle.setLicensePlate("USR-" + UUID.randomUUID().toString().substring(0, 8));
        vehicle.setVehicleType(VehicleType.CAR);
        vehicle.setStatus(VehicleStatus.MAINTENANCE);
        vehicle.setRegisteredAt(LocalDateTime.now());
        return vehicleRepository.saveAndFlush(vehicle);
    }

    private Intervention createIntervention(Vehicle vehicle, AppUser technician, InterventionStatus status) {
        Intervention intervention = new Intervention();
        intervention.setVehicle(vehicle);
        intervention.setTechnician(technician);
        intervention.setStatus(status);
        intervention.setOpenedAt(LocalDateTime.now());
        if (status == InterventionStatus.CLOSED) {
            intervention.setClosedAt(LocalDateTime.now());
        }
        return interventionRepository.saveAndFlush(intervention);
    }
}