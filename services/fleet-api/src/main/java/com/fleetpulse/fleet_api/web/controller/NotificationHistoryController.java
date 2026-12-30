package com.fleetpulse.fleet_api.web.controller;

import com.fleetpulse.fleet_api.domain.entity.AppUser;
import com.fleetpulse.fleet_api.domain.enums.NotificationStatus;
import com.fleetpulse.fleet_api.security.CurrentUserResolver;
import com.fleetpulse.fleet_api.service.NotificationHistoryService;
import com.fleetpulse.fleet_api.web.dto.request.CreateNotificationRequest;
import com.fleetpulse.fleet_api.web.dto.response.NotificationHistoryResponse;
import io.swagger.v3.oas.annotations.Operation;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;

import java.util.UUID;

@RestController
@RequestMapping("/api/notifications-history")
@RequiredArgsConstructor
public class NotificationHistoryController {

    private final NotificationHistoryService notificationHistoryService;
    private final CurrentUserResolver currentUserResolver;

    @GetMapping
    @PreAuthorize("hasAnyRole('ADMIN', 'FLEET_MANAGER')")
    @Operation(summary = "List notification history")
    public Page<NotificationHistoryResponse> findAll(
            @RequestParam(required = false) UUID alertId,
            @RequestParam(required = false) NotificationStatus status,
            @RequestParam(required = false) UUID fleetId,
            @PageableDefault(sort = "sentAt", direction = Sort.Direction.DESC) Pageable pageable) {
        return notificationHistoryService.findAll(alertId, status, fleetId, pageable);
    }

    @PostMapping
    @PreAuthorize("hasRole('NOTIFICATION_SERVICE')")
    @Operation(summary = "Create notification history")
    public ResponseEntity<NotificationHistoryResponse> create(@Valid @RequestBody CreateNotificationRequest request) {
        NotificationHistoryResponse response = notificationHistoryService.create(
                request.alertId(), request.sentTo(), request.channel(), request.status());
        return ResponseEntity.status(HttpStatus.CREATED).body(response);
    }

    @GetMapping("/my-fleet-notifications")
    @PreAuthorize("hasRole('FLEET_MANAGER')")
    @Operation(summary = "List notifications for alerts in fleets managed by the current user")
    public Page<NotificationHistoryResponse> findMyFleetNotifications(
            @AuthenticationPrincipal Jwt jwt,
            @RequestParam(required = false) UUID alertId,
            @RequestParam(required = false) NotificationStatus status,
            @RequestParam(required = false) UUID fleetId,
            @PageableDefault(sort = "sentAt", direction = Sort.Direction.DESC) Pageable pageable) {
        AppUser currentUser = currentUserResolver.resolve(jwt);
        return notificationHistoryService.findMyFleetNotifications(currentUser.getId(), alertId,
                status, fleetId, pageable);
    }
}