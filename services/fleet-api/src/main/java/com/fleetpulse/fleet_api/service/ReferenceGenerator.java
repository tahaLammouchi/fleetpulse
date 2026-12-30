package com.fleetpulse.fleet_api.service;

import com.fleetpulse.fleet_api.repository.AlertRepository;
import com.fleetpulse.fleet_api.repository.InterventionRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

/**
 * Generates unique business references for alerts and interventions.
 *
 * <p>The numeric source is a PostgreSQL sequence ({@code alert_ref_seq} /
 * {@code intervention_ref_seq}) consumed through {@code nextval}; the raw
 * sequence value is then formatted into the domain reference
 * {@code #ALT-0842-P0217} / {@code #INT-0842-P0217}.
 *
 * <p>Collision safety is provided by the sequence (atomic and monotonic) and
 * reinforced by the partial unique indexes {@code uq_alert_ref} /
 * {@code uq_intervention_ref} on the {@code ref} columns.
 */
@Component
@RequiredArgsConstructor
public class ReferenceGenerator {

    private final AlertRepository alertRepository;
    private final InterventionRepository interventionRepository;

    public String nextAlertRef() {
        return format("ALT", alertRepository.nextAlertRefSequence());
    }

    public String nextInterventionRef() {
        return format("INT", interventionRepository.nextInterventionRefSequence());
    }

    private String format(String prefix, long sequence) {
        String digits = String.format("%08d", sequence);
        String firstGroup = digits.substring(digits.length() - 8, digits.length() - 4);
        String secondGroup = digits.substring(digits.length() - 4);
        return "#" + prefix + "-" + firstGroup + "-P" + secondGroup;
    }
}
