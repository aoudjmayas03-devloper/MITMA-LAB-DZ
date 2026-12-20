# CSRF Protection Primitives

## Status

This milestone adds small, tested primitives only. It does not install
middleware, issue cookies, persist synchronizer tokens, or enable administrator
HTTP routes. The caller must store each CSRF token server-side and bind it to
one authenticated session. A token from one session must never be accepted for
another session.

## Token handling

Generate a high-entropy synchronizer token with `generate_csrf_token`.
Store it in the server-side session record or a dedicated session-bound store.
Return it to the authenticated browser through a response mechanism designed
for CSRF tokens (it must not be the HttpOnly session cookie). On a state-changing
request, compare the presented token with the stored token using
`validate_csrf_token`. Reject missing, malformed, or mismatched values.

Do not put CSRF tokens in URLs or logs. Rotate the token when the authenticated
session is rotated. Do not accept a token from a different session.

## Origin validation

Use `is_trusted_origin` with an explicit set of configured origins. Matching
is exact on scheme, host, and port. Wildcards, suffix matches, paths, query
strings, fragments, user information, and non-local plain HTTP origins are
rejected. Plain HTTP is permitted only for explicitly configured localhost
development origins.

The reverse proxy and deployment must preserve the browser Origin header
correctly. Missing Origin should be handled by an explicit deployment policy;
it must not silently bypass CSRF token validation.

## Integration gate

Before using these helpers in routes, add a persistent session-bound CSRF token
storage strategy and integration tests for:
- token issuance and rotation with session lifecycle;
- rejection of cross-session token reuse;
- rejection of missing and invalid tokens on every state-changing route;
- exact Origin allowlisting and production HTTPS enforcement;
- logout, expiry, and administrator deactivation;
- CORS configuration without wildcard credentialed origins.

These helpers do not replace authentication, authorization, SameSite cookies,
or a deployment-specific security review.
