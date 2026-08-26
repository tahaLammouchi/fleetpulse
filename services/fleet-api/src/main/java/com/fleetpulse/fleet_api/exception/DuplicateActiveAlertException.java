package com.fleetpulse.fleet_api.exception;

public class DuplicateActiveAlertException extends RuntimeException {
    public DuplicateActiveAlertException(String message) {
        super(message);
    }
}
