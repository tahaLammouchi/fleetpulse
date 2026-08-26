package com.fleetpulse.fleet_api.web.mapper;

import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.entity.Fleet;
import com.fleetpulse.fleet_api.web.dto.response.FleetResponse;
import com.fleetpulse.fleet_api.web.dto.response.UserSummaryResponse;
import org.mapstruct.Mapper;
import org.mapstruct.Mapping;
import org.mapstruct.Named;

@Mapper(componentModel = "spring")
public interface FleetMapper {

    @Mapping(target = "vehicleCount", ignore = true)
    @Mapping(
            target = "manager",
            source = "manager",
            qualifiedByName = "toSummaryIfPresent"
    )
    FleetResponse toResponse(Fleet fleet);

    default FleetResponse toResponseWithCount(
            Fleet fleet,
            long vehicleCount
    ) {
        return new FleetResponse(
                fleet.getId(),
                fleet.getName(),
                vehicleCount,
                toSummaryIfPresent(fleet.getManager()),
                fleet.getCreatedAt(),
                fleet.getUpdatedAt()
        );
    }

    @Named("toSummaryIfPresent")
    default UserSummaryResponse toSummaryIfPresent(AppUser user) {
        if (user == null) {
            return null;
        }

        return new UserSummaryResponse(
                user.getId(),
                user.getFullName(),
                user.getEmail()
        );
    }
}