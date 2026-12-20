# Administrator Security and RBAC

## Scope

This milestone adds a tenant-scoped administrator record, explicit custom
permission grants, an audit-record reference to an administrator, and a
small deny-by-default authorization policy helper.

## Roles

- `tenant_admin`: user and sensor administration plus event/audit read access.
- `security_analyst`: read-only access to sensors, events, and audit records.
- `read_only`: read-only access to sensors, events, and audit records.
- Unknown roles receive no role permissions.

Custom grants can add only permissions from the fixed application allowlist.
They cannot introduce arbitrary permission names.

## Trust boundary

The `AdminPrincipal` must be built by trusted server code after authenticating
the administrator and loading the administrator's tenant, role, active state,
and custom grants from the database. Never construct it from client-supplied
role or tenant fields.

This milestone does not implement login, password storage, session issuance,
MFA, an identity-provider integration, user provisioning, or admin HTTP routes.
No admin route should be enabled until those controls and route-level
authorization are implemented and reviewed.

## Tenant isolation and audit

Administrator identities and custom permission grants are tenant-scoped.
Composite foreign keys prevent a grant or administrator audit reference from
being attached across tenant boundaries. The new audit reference is nullable
to preserve existing sensor/system audit records.

## Transaction and deployment

Migration `0004_admin_rbac` follows `0003_sensor_scope_grants`.
Apply migrations deliberately in a test database before any deployment.
The migration and authorization tests have not yet been confirmed by CI.

## External identity integration boundary

Administrator records are bound to a tenant membership plus an immutable
external identity pair (`identity_provider`, `subject_id`). The same external
identity may have a separate membership in another tenant. Email is retained
as a contact/display attribute and is not used as the authentication key.

`load_admin_principal` accepts only issuer and subject values supplied by
trusted authentication middleware after full OIDC token validation. It does
not validate tokens itself. Before calling it, the integration must validate
signature against trusted issuer keys, exact issuer, audience, expiry, and
nonce/state as appropriate. Unknown subjects are not auto-provisioned.
