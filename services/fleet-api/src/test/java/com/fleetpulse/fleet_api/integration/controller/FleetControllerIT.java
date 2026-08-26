package com.fleetpulse.fleet_api.integration.controller;

import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.entity.Fleet;
import com.fleetpulse.fleet_api.domain.enums.UserRole;
import com.fleetpulse.fleet_api.domain.enums.UserStatus;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.integration.TestSecurityBeans;
import com.fleetpulse.fleet_api.repository.AppUserRepository;
import com.fleetpulse.fleet_api.repository.FleetRepository;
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

import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;

@AutoConfigureMockMvc
@SpringBootTest
@ActiveProfiles("test")
@Import(TestSecurityBeans.class)
class FleetControllerIT extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private FleetRepository fleetRepository;

    @Autowired
    private AppUserRepository appUserRepository;

    @MockitoBean
    private CurrentUserResolver currentUserResolver;

    private WebTestClient webTestClient;

    private UUID fleetId;
    private AppUser fleetManager;

    @BeforeEach
    void initWebTestClient() {
        webTestClient = MockMvcWebTestClient.bindTo(mockMvc).build();
    }

    @BeforeEach
    void setUp() {
        Fleet fleet = new Fleet();
        fleet.setName("Setup Fleet");
        fleet = fleetRepository.saveAndFlush(fleet);
        fleetId = fleet.getId();

        fleetManager = new AppUser();
        fleetManager.setKeycloakId("fm-subject-fleet-001");
        fleetManager.setEmail("fm-fleet@test.com");
        fleetManager.setFullName("Fleet Manager Test");
        fleetManager.setRole(UserRole.FLEET_MANAGER);
        fleetManager.setStatus(UserStatus.ENABLED);
        fleetManager = appUserRepository.saveAndFlush(fleetManager);

        when(currentUserResolver.resolve(any())).thenReturn(fleetManager);
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldCreateFleet() {
        webTestClient.post()
                .uri("/api/fleets")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"name\": \"Integration Fleet\"}")
                .exchange()
                .expectStatus().isCreated()
                .expectBody()
                .jsonPath("$.name").isEqualTo("Integration Fleet")
                .jsonPath("$.id").isNotEmpty();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldGetAllFleets() {
        webTestClient.get()
                .uri("/api/fleets")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldGetFleetById() {
        webTestClient.get()
                .uri("/api/fleets/{id}", fleetId)
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.name").isEqualTo("Setup Fleet");
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldUpdateFleet() {
        webTestClient.put()
                .uri("/api/fleets/{id}", fleetId)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"name\": \"Updated Fleet\"}")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.name").isEqualTo("Updated Fleet");
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldDeleteFleet() {
        webTestClient.delete()
                .uri("/api/fleets/{id}", fleetId)
                .exchange()
                .expectStatus().isNoContent();
    }

    @Test
    void shouldReturn401WhenUnauthenticated() {
        webTestClient.get()
                .uri("/api/fleets")
                .exchange()
                .expectStatus().isUnauthorized();
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldAllowFleetManagerToRead() {
        webTestClient.get()
                .uri("/api/fleets")
                .exchange()
                .expectStatus().isOk();
    }

    @Test
    @WithMockUser(roles = "TECHNICIAN")
    void shouldRejectTechnicianCreatingFleet() {
        webTestClient.post()
                .uri("/api/fleets")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"name\": \"Unauthorized\"}")
                .exchange()
                .expectStatus().isForbidden();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldRejectInvalidFleetName() {
        webTestClient.post()
                .uri("/api/fleets")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"name\": \"\"}")
                .exchange()
                .expectStatus().isBadRequest();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldAssignManagerToFleet() {
        AppUser manager = createManager("kc-new-mgr", "newmgr@test.com");

        webTestClient.patch()
                .uri("/api/fleets/{id}/manager", fleetId)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"managerId\": \"" + manager.getId() + "\"}")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.id").isEqualTo(fleetId.toString());
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldRejectNonAdminAssigningManager() {
        AppUser manager = createManager("kc-rejected-mgr", "rejmgr@test.com");

        webTestClient.patch()
                .uri("/api/fleets/{id}/manager", fleetId)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"managerId\": \"" + manager.getId() + "\"}")
                .exchange()
                .expectStatus().isForbidden();
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void shouldRejectAssigningNonFleetManagerUser() {
        AppUser technician = new AppUser();
        technician.setKeycloakId("kc-tech-assign");
        technician.setEmail("tech-assign@test.com");
        technician.setFullName("Technician Assign");
        technician.setRole(UserRole.TECHNICIAN);
        technician.setStatus(UserStatus.ENABLED);
        technician = appUserRepository.saveAndFlush(technician);

        webTestClient.patch()
                .uri("/api/fleets/{id}/manager", fleetId)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"managerId\": \"" + technician.getId() + "\"}")
                .exchange()
                .expectStatus().isEqualTo(409);
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldGetMyFleets() {
        Fleet myFleet = new Fleet();
        myFleet.setName("My Managed Fleet");
        myFleet.setManager(fleetManager);
        fleetRepository.saveAndFlush(myFleet);

        webTestClient.get()
                .uri("/api/fleets/my-fleets")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(1)
                .jsonPath("$.content[0].name").isEqualTo("My Managed Fleet");
    }

    @Test
    @WithMockUser(roles = "FLEET_MANAGER")
    void shouldReturnEmptyPageWhenManagerHasNoFleets() {
        AppUser emptyManager = createManager("kc-empty-mgr", "emptymgr@test.com");
        when(currentUserResolver.resolve(any())).thenReturn(emptyManager);

        webTestClient.get()
                .uri("/api/fleets/my-fleets")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.content").isArray()
                .jsonPath("$.content.length()").isEqualTo(0);
    }

    @Test
    @WithMockUser(roles = "TECHNICIAN")
    void shouldRejectTechnicianAccessingMyFleets() {
        webTestClient.get()
                .uri("/api/fleets/my-fleets")
                .exchange()
                .expectStatus().isForbidden();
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
}