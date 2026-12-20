# Sensor Authentication

## Status

The repository now contains a credential-verification primitive and a schema
for storing derived credential material. It is not yet wired to an HTTP route,
device enrollment workflow, secret manager, or production key-rotation process.
No public ingestion endpoint is enabled.

## Storage model

A sensor credential record stores:
- a random per-credential salt;
- a PBKDF2-HMAC-SHA256 derived verifier;
- the iteration count needed to verify it;
- creation, optional expiry, and optional revocation timestamps;
- an active flag and tenant/sensor ownership.

The presented secret is never a database field. It must not be written to
logs, telemetry, API responses, source control, or support tickets. Production
provisioning must deliver a high-entropy secret through a separately secured
enrollment channel and display it only at issuance time.

## Verification boundary

`verify_sensor_secret` checks the derived verifier with constant-time digest
comparison and rejects inactive, revoked, expired, or malformed credentials.
Successful verification alone does not authorize event submission. The server
must then load the sensor and its current tenant, asset scope, event-family
scope, and active state from trusted persistence before constructing a
`SensorPrincipal`. Never trust tenant IDs, sensor IDs, or permissions supplied
inside an event body or self-asserted token claims.

## Operational requirements before deployment

- HTTPS/TLS and authenticated device enrollment;
- rate limiting and monitoring at the future authentication boundary;
- rotation and immediate revocation procedures;
- secret delivery and storage controls appropriate to the deployment;
- audit events that exclude secret values and derived verifier material;
- PostgreSQL migration and integration tests;
- review of algorithm parameters against the deployment threat model.

This implementation is a defensive foundation, not a claim of production
readiness or a complete authentication system.
