package com.fleetpulse.fleet_api.integration.repository;

import com.fleetpulse.fleet_api.integration.AbstractIntegrationTest;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;

import static org.assertj.core.api.Assertions.assertThat;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@ActiveProfiles("test")
class FlywayMigrationIT extends AbstractIntegrationTest {

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Test
    void shouldApplyV19UserColumns() {
        assertThat(hasColumn("app_user", "phone_number")).isTrue();
        assertThat(hasColumn("app_user", "date_of_birth")).isTrue();
    }

    @Test
    void shouldApplyV19VehicleColumns() {
        assertThat(hasColumn("vehicle", "year_of_construction")).isTrue();
        assertThat(hasColumn("vehicle", "fuel_type")).isTrue();
        assertThat(hasColumn("vehicle", "gearbox_type")).isTrue();
    }

    @Test
    void shouldApplyV19AlertAndInterventionColumns() {
        assertThat(hasColumn("alert", "title")).isTrue();
        assertThat(hasColumn("alert", "ref")).isTrue();
        assertThat(hasColumn("intervention", "title")).isTrue();
        assertThat(hasColumn("intervention", "ref")).isTrue();
    }

    @Test
    void shouldCreateReferenceSequences() {
        Long alertValue = jdbcTemplate.queryForObject(
                "SELECT nextval('alert_ref_seq')", Long.class);
        Long interventionValue = jdbcTemplate.queryForObject(
                "SELECT nextval('intervention_ref_seq')", Long.class);

        assertThat(alertValue).isNotNull().isPositive();
        assertThat(interventionValue).isNotNull().isPositive();
    }

    private boolean hasColumn(String table, String column) {
        Integer count = jdbcTemplate.queryForObject("""
                SELECT COUNT(*) FROM information_schema.columns
                WHERE table_name = ? AND column_name = ?
                """, Integer.class, table, column);
        return count != null && count == 1;
    }
}
