package com.fleetpulse.fleet_api.specification;

import com.fleetpulse.fleet_api.domain.entity.Fleet;
import org.springframework.data.jpa.domain.Specification;

import java.util.UUID;

public class FleetSpecifications {

    public static Specification<Fleet> nameContains(String search) {
        return (root, query, cb) -> search == null || search.isBlank()
                ? null
                : cb.like(cb.lower(root.get("name")), "%" + search.toLowerCase() + "%");
    }

    public static Specification<Fleet> hasManagerId(UUID managerId) {
        return (root, query, cb) -> managerId == null
                ? null
                : cb.equal(root.get("manager").get("id"), managerId);
    }
}