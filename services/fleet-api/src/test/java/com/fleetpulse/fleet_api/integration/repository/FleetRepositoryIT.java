package com.fleetpulse.fleet_api.integration.repository;

import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.entity.Fleet;
import com.fleetpulse.fleet_api.domain.enums.UserRole;
import com.fleetpulse.fleet_api.domain.enums.UserStatus;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.repository.AppUserRepository;
import com.fleetpulse.fleet_api.repository.FleetRepository;
import com.fleetpulse.fleet_api.specification.FleetSpecifications;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.test.context.ActiveProfiles;

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@ActiveProfiles("test")
class FleetRepositoryIT extends AbstractIntegrationTest {

    @Autowired
    private FleetRepository fleetRepository;

    @Autowired
    private AppUserRepository appUserRepository;

    @Test
    void shouldSaveAndFindFleet() {
        Fleet fleet = new Fleet();
        fleet.setName("Logistics Fleet");

        Fleet saved = fleetRepository.save(fleet);
        assertThat(saved.getId()).isNotNull();
        assertThat(saved.getName()).isEqualTo("Logistics Fleet");
        assertThat(saved.getCreatedAt()).isNotNull();

        Optional<Fleet> found = fleetRepository.findById(saved.getId());
        assertThat(found).isPresent();
        assertThat(found.get().getName()).isEqualTo("Logistics Fleet");
    }

    @Test
    void shouldFindAllFleets() {
        Fleet fleet1 = new Fleet();
        fleet1.setName("Fleet Alpha");
        fleetRepository.save(fleet1);

        Fleet fleet2 = new Fleet();
        fleet2.setName("Fleet Beta");
        fleetRepository.save(fleet2);

        assertThat(fleetRepository.findAll()).hasSize(2);
    }

    @Test
    void shouldCountFleets() {
        fleetRepository.save(createFleet("Count Test Fleet"));
        assertThat(fleetRepository.count()).isPositive();
    }

    @Test
    void shouldEnforceNotNullName() {
        Fleet fleet = new Fleet();
        assertThrows(Exception.class,
                () -> fleetRepository.saveAndFlush(fleet));
    }

    @Test
    void shouldFilterFleetsByManagerId() {
        AppUser manager1 = createManager("kc-mgr-1", "mgr1@test.com");
        AppUser manager2 = createManager("kc-mgr-2", "mgr2@test.com");

        Fleet fleet1 = createFleet("Manager1 Fleet");
        fleet1.setManager(manager1);
        fleetRepository.saveAndFlush(fleet1);

        Fleet fleet2 = createFleet("Manager2 Fleet");
        fleet2.setManager(manager2);
        fleetRepository.saveAndFlush(fleet2);

        Fleet unmanaged = createFleet("Unmanaged Fleet");
        fleetRepository.saveAndFlush(unmanaged);

        Specification<Fleet> spec = FleetSpecifications.hasManagerId(manager1.getId());
        var results = fleetRepository.findAll(spec, PageRequest.of(0, 10));

        assertThat(results.getTotalElements()).isEqualTo(1);
        assertThat(results.getContent().get(0).getName()).isEqualTo("Manager1 Fleet");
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

    private Fleet createFleet(String name) {
        Fleet fleet = new Fleet();
        fleet.setName(name);
        return fleetRepository.save(fleet);
    }
}