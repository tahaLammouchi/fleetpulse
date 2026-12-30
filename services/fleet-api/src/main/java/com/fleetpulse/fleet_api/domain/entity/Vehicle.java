package com.fleetpulse.fleet_api.domain.entity;

import com.fleetpulse.fleet_api.domain.enums.FuelType;
import com.fleetpulse.fleet_api.domain.enums.GearboxType;
import com.fleetpulse.fleet_api.domain.enums.VehicleStatus;
import com.fleetpulse.fleet_api.domain.enums.VehicleType;
import jakarta.persistence.*;
import lombok.Getter;
import lombok.Setter;

import java.time.LocalDateTime;

@Getter
@Setter
@Entity
@Table(name = "vehicle", indexes = {
        @Index(name = "idx_vehicle_fleet", columnList = "fleet_id"),
        @Index(name = "idx_vehicle_type_status", columnList = "vehicle_type, status"),
        @Index(name = "idx_vehicle_brand_model", columnList = "brand, model"),
        @Index(name = "idx_vehicle_fuel_type", columnList = "fuel_type"),
        @Index(name = "idx_vehicle_gearbox_type", columnList = "gearbox_type")
})
public class Vehicle extends DomainEntity {

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "fleet_id", nullable = false)
    private Fleet fleet;

    @Column(unique = true, nullable = false, length = 20)
    private String licensePlate;

    private String brand;
    private String model;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private VehicleType vehicleType;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private VehicleStatus status;

    @Column(nullable = false)
    private LocalDateTime registeredAt;

    private Integer yearOfConstruction;

    @Enumerated(EnumType.STRING)
    @Column(length = 50)
    private FuelType fuelType;

    @Enumerated(EnumType.STRING)
    @Column(length = 50)
    private GearboxType gearboxType;
}
