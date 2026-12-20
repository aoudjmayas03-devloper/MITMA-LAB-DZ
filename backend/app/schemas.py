"""Validated schemas for safe, synthetic indicator analysis.

These records are demonstrations, not raw packet captures or credentials.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SyntheticIndicator(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario: Literal[
        "arp_identity_change",
        "unexpected_dhcp_server",
        "dns_resolver_change",
        "unknown_wifi_access_point",
        "certificate_validation_failure",
    ]
    asset_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.:-]+$")
    observed_change: bool
    trusted_baseline_available: bool = True
    source_is_authorized: bool = True


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario: str
    status: Literal["insufficient_data", "review_recommended", "no_rule_match"]
    confidence: float = Field(ge=0.0, le=1.0)
    risk_level: Literal["undetermined", "low", "moderate", "high"]
    reasons: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
