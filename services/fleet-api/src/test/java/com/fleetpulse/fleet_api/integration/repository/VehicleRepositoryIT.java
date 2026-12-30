package com.fleetpulse.fleet_api.integration.repository;

import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.entity.Fleet;
import com.fleetpulse.fleet_api.domain.entity.Vehicle;
import com.fleetpulse.fleet_api.domain.enums.FuelType;
import com.fleetpulse.fleet_api.domain.enums.GearboxType;
import com.fleetpulse.fleet_api.domain.enums.UserRole;
import com.fleetpulse.fleet_api.domain.enums.UserStatus;
import com.fleetpulse.fleet_api.domain.enums.VehicleStatus;
import com.fleetpulse.fleet_api.domain.enums.VehicleType;
import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import com.fleetpulse.fleet_api.repository.AppUserRepository;
import com.fleetpulse.fleet_api.repository.FleetRepository;
import com.fleetpulse.fleet_api.repository.VehicleRepository;
import com.fleetpulse.fleet_api.specification.VehicleSpecifications;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.test.context.ActiveProfiles;

import java.time.LocalDateTime;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@ActiveProfiles("test")
class VehicleRepositoryIT extends AbstractIntegrationTest {

    @Autowired
    private VehicleRepository vehicleRepository;

    @Autowired
    private FleetRepository fleetRepository;

    @Autowired
    private AppUserRepository appUserRepository;

    @Test
    void shouldSaveAndFindVehicle() {
        Fleet fleet = createFleet("Vehicle Fleet");
        Vehicle vehicle = createVehicle(fleet, "AB-123-CD", VehicleType.CAR);

        assertThat(vehicle.getId()).isNotNull();
        assertThat(vehicle.getLicensePlate()).isEqualTo("AB-123-CD");
        assertThat(vehicle.getFleet().getId()).isEqualTo(fleet.getId());
    }

    @Test
    void shouldEnforceUniqueLicensePlate() {
        Fleet fleet = createFleet("Unique Plate Fleet");
        createVehicle(fleet, "UNIQUE-01", VehicleType.TRUCK);

        Vehicle duplicate = new Vehicle();
        duplicate.setFleet(fleet);
        duplicate.setLicensePlate("UNIQUE-01");
        duplicate.setVehicleType(VehicleType.TRUCK);
        duplicate.setStatus(VehicleStatus.ACTIVE);
        duplicate.setRegisteredAt(LocalDateTime.now());

        assertThrows(Exception.class, () -> vehicleRepository.saveAndFlush(duplicate));
    }

    @Test
    void shouldEnforceForeignKeyConstraint() {
        Vehicle vehicle = new Vehicle();
        vehicle.setLicensePlate("NO-FLEET-01");
        vehicle.setVehicleType(VehicleType.CAR);
        vehicle.setStatus(VehicleStatus.ACTIVE);
        vehicle.setRegisteredAt(LocalDateTime.now());

        assertThrows(Exception.class, () -> vehicleRepository.saveAndFlush(vehicle));
    }

    @Test
    void shouldCountVehiclesByFleetId() {
        Fleet fleet = createFleet("Count Fleet");
        createVehicle(fleet, "C-001", VehicleType.VAN);
        createVehicle(fleet, "C-002", VehicleType.TRUCK);

        assertThat(vehicleRepository.countByFleetId(fleet.getId())).isEqualTo(2);
    }

    @Test
    void shouldCheckLicensePlateExists() {
        Fleet fleet = createFleet("Exists Fleet");
        createVehicle(fleet, "EXISTS-01", VehicleType.CAR);

        assertThat(vehicleRepository.existsByLicensePlate("EXISTS-01")).isTrue();
        assertThat(vehicleRepository.existsByLicensePlate("NONEXISTENT")).isFalse();
    }

    @Test
    void shouldFindVehiclesByFleetIdPaginated() {
        Fleet fleet = createFleet("Paginated Fleet");
        for (int i = 0; i < 5; i++) {
            createVehicle(fleet, "PAG-" + i, VehicleType.CAR);
        }

        assertThat(vehicleRepository.findByFleetId(fleet.getId(), PageRequest.of(0, 3)))
                .hasSize(3);
        assertThat(vehicleRepository.findByFleetId(fleet.getId(), PageRequest.of(1, 3)))
                .hasSize(2);
    }

    @Test
    void shouldCreateVehicleWithAllFields() {
        Fleet fleet = createFleet("Full Fields Fleet");
        Vehicle vehicle = new Vehicle();
        vehicle.setFleet(fleet);
        vehicle.setLicensePlate("FULL-001");
        vehicle.setBrand("Renault");
        vehicle.setModel("Master");
        vehicle.setVehicleType(VehicleType.VAN);
        vehicle.setStatus(VehicleStatus.ACTIVE);
        vehicle.setRegisteredAt(LocalDateTime.of(2025, 1, 15, 10, 0));

        Vehicle saved = vehicleRepository.saveAndFlush(vehicle);
        assertThat(saved.getBrand()).isEqualTo("Renault");
        assertThat(saved.getModel()).isEqualTo("Master");
        assertThat(saved.getStatus()).isEqualTo(VehicleStatus.ACTIVE);
    }

    @Test
    void shouldFilterVehiclesByManagerId() {
        AppUser manager1 = createManager("kc-mgr-v1", "mgrv1@test.com");
        AppUser manager2 = createManager("kc-mgr-v2", "mgrv2@test.com");

        Fleet fleet1 = createFleet("Manager1 Vehicle Fleet");
        fleet1.setManager(manager1);
        fleetRepository.saveAndFlush(fleet1);

        Fleet fleet2 = createFleet("Manager2 Vehicle Fleet");
        fleet2.setManager(manager2);
        fleetRepository.saveAndFlush(fleet2);

        createVehicle(fleet1, "MGR1-01", VehicleType.CAR);
        createVehicle(fleet1, "MGR1-02", VehicleType.VAN);
        createVehicle(fleet2, "MGR2-01", VehicleType.TRUCK);

        Specification<Vehicle> spec = VehicleSpecifications.hasManagerId(manager1.getId());
        var results = vehicleRepository.findAll(spec, PageRequest.of(0, 10));

        assertThat(results.getTotalElements()).isEqualTo(2);
        assertThat(results.getContent()).extracting(Vehicle::getLicensePlate)
                .containsExactlyInAnyOrder("MGR1-01", "MGR1-02");
    }

    @Test
    void shouldPersistNewVehicleFields() {
        Fleet fleet = createFleet("New Fields Fleet");
        Vehicle vehicle = new Vehicle();
        vehicle.setFleet(fleet);
        vehicle.setLicensePlate("NEWF-001");
        vehicle.setVehicleType(VehicleType.CAR);
        vehicle.setStatus(VehicleStatus.ACTIVE);
        vehicle.setRegisteredAt(LocalDateTime.now());
        vehicle.setYearOfConstruction(2021);
        vehicle.setFuelType(FuelType.HYBRID);
        vehicle.setGearboxType(GearboxType.AUTOMATIC);

        Vehicle saved = vehicleRepository.saveAndFlush(vehicle);
        Vehicle reloaded = vehicleRepository.findById(saved.getId()).orElseThrow();

        assertThat(reloaded.getYearOfConstruction()).isEqualTo(2021);
        assertThat(reloaded.getFuelType()).isEqualTo(FuelType.HYBRID);
        assertThat(reloaded.getGearboxType()).isEqualTo(GearboxType.AUTOMATIC);
    }

    @Test
    void shouldFilterVehiclesByFuelTypeAndGearboxType() {
        Fleet fleet = createFleet("Fuel Filter Fleet");
        Vehicle diesel = createVehicleWithSpecs(fleet, "FUEL-01", FuelType.DIESEL, GearboxType.MANUAL);
        createVehicleWithSpecs(fleet, "FUEL-02", FuelType.ELECTRIC, GearboxType.AUTOMATIC);
        createVehicleWithSpecs(fleet, "FUEL-03", FuelType.ELECTRIC, GearboxType.MANUAL);

        Specification<Vehicle> electricManual = VehicleSpecifications
                .hasFuelType(FuelType.ELECTRIC)
                .and(VehicleSpecifications.hasGearboxType(GearboxType.MANUAL));
        var results = vehicleRepository.findAll(electricManual, PageRequest.of(0, 10));

        assertThat(results.getTotalElements()).isEqualTo(1);
        assertThat(results.getContent()).extracting(Vehicle::getLicensePlate)
                .containsExactly("FUEL-03");

        Specification<Vehicle> dieselOnly = VehicleSpecifications.hasFuelType(FuelType.DIESEL);
        assertThat(vehicleRepository.findAll(dieselOnly, PageRequest.of(0, 10)).getContent())
                .extracting(Vehicle::getId)
                .containsExactly(diesel.getId());
    }

    @Test
    void shouldIgnoreNullFilterSpecifications() {
        Fleet fleet = createFleet("Null Filter Fleet");
        createVehicle(fleet, "NULLF-01", VehicleType.CAR);
        createVehicle(fleet, "NULLF-02", VehicleType.VAN);

        Specification<Vehicle> spec = VehicleSpecifications
                .hasFuelType(null)
                .and(VehicleSpecifications.hasGearboxType(null));

        assertThat(vehicleRepository.findAll(spec, PageRequest.of(0, 10)).getTotalElements())
                .isEqualTo(2);
    }

    private Vehicle createVehicleWithSpecs(Fleet fleet, String plate,
                                           FuelType fuelType, GearboxType gearboxType) {
        Vehicle vehicle = new Vehicle();
        vehicle.setFleet(fleet);
        vehicle.setLicensePlate(plate);
        vehicle.setVehicleType(VehicleType.CAR);
        vehicle.setStatus(VehicleStatus.ACTIVE);
        vehicle.setRegisteredAt(LocalDateTime.now());
        vehicle.setFuelType(fuelType);
        vehicle.setGearboxType(gearboxType);
        return vehicleRepository.saveAndFlush(vehicle);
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
        return fleetRepository.saveAndFlush(fleet);
    }

    private Vehicle createVehicle(Fleet fleet, String plate, VehicleType type) {
        Vehicle vehicle = new Vehicle();
        vehicle.setFleet(fleet);
        vehicle.setLicensePlate(plate);
        vehicle.setVehicleType(type);
        vehicle.setStatus(VehicleStatus.ACTIVE);
        vehicle.setRegisteredAt(LocalDateTime.now());
        return vehicleRepository.saveAndFlush(vehicle);
    }
}