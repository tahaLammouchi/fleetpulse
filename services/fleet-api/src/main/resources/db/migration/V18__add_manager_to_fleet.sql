-- ============================================================
-- V18__add_manager_to_fleet.sql
-- Add nullable manager FK to fleet table.
-- Existing fleets keep manager_id = NULL (normal business state).
-- ============================================================

ALTER TABLE fleet
    ADD COLUMN manager_id UUID NULL;

ALTER TABLE fleet
    ADD CONSTRAINT fk_fleet_manager
        FOREIGN KEY (manager_id) REFERENCES app_user (id) ON DELETE SET NULL;

CREATE INDEX idx_fleet_manager ON fleet (manager_id);
