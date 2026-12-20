"""Fail-closed validation for trusted OIDC provider configuration.

This module validates static deployment configuration only. It does not fetch
discovery documents, exchange codes, or validate tokens.
"""
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class OIDCProviderConfig:
    issuer: str
    client_id: str
    redirect_uri: str
    allowed_post_login_redirects: frozenset[str]


def _absolute_url(value: str, *, production: bool, allow_path: bool) -> bool:
    if not isinstance(value, str) or not value or value.strip() != value:
        return False
    try:
        parsed = urlsplit(value)
        if parsed.scheme not in ({"https"} if production else {"https", "http"}):
            return False
        if not parsed.hostname or parsed.username is not None or parsed.password is not None:
            return False
        if parsed.query or parsed.fragment:
            return False
        if not production and parsed.scheme == "http":
            if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
                return False
        if not allow_path and parsed.path not in ("", "/"):
            return False
        _ = parsed.port
        return True
    except (ValueError, UnicodeError):
        return False


def validate_oidc_provider_config(
    config: OIDCProviderConfig,
    *,
    production: bool = True,
) -> None:
    """Raise ValueError unless issuer, client, callback and redirects are trusted."""
    if not isinstance(config.client_id, str) or not config.client_id.strip():
        raise ValueError("OIDC client_id must be configured.")
    if not _absolute_url(config.issuer, production=production, allow_path=True):
        raise ValueError("OIDC issuer must be an absolute trusted HTTPS URL.")
    if not _absolute_url(config.redirect_uri, production=production, allow_path=True):
        raise ValueError("OIDC redirect_uri must be an absolute trusted URL.")
    if not config.allowed_post_login_redirects:
        raise ValueError("At least one exact post-login redirect must be configured.")
    for target in config.allowed_post_login_redirects:
        if not _absolute_url(target, production=production, allow_path=True):
            raise ValueError("Post-login redirects must be absolute trusted URLs.")


def is_allowed_post_login_redirect(
    target: str,
    *,
    allowed_redirects: frozenset[str] | set[str],
) -> bool:
    """Allow only exact preconfigured redirect strings; no prefix matching."""
    return isinstance(target, str) and target in allowed_redirects


def require_exact_discovery_issuer(*, configured_issuer: str, discovered_issuer: str) -> None:
    """Reject discovery metadata unless its issuer exactly matches trusted config."""
    if (
        not isinstance(configured_issuer, str)
        or not isinstance(discovered_issuer, str)
        or not configured_issuer
        or discovered_issuer != configured_issuer
    ):
        raise ValueError("OIDC discovery issuer does not match trusted configuration.")
