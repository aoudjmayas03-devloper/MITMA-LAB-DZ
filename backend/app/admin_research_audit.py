"""Tenant-scoped, permission-checked read access to research audit events.

This service deliberately exposes no HTTP route. Its caller must supply an
AdminPrincipal loaded from a validated server-side administrator session.
"""
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from .admin_rbac import AdminPrincipal, authorize_admin_action
from .persistence import AIResearchExperimentAudit


@dataclass(frozen=True)
class ResearchAuditEventView:
    id: UUID
    experiment_id: str
    action: str
    report_sha256: str
    actor_ref: str
    created_at: datetime


@dataclass(frozen=True)
class ResearchAuditReadResult:
    allowed: bool
    reason: str
    events: tuple[ResearchAuditEventView, ...] = ()


def list_research_audit_as_admin(
    session: Session,
    *,
    principal: AdminPrincipal,
    limit: int = 50,
    offset: int = 0,
) -> ResearchAuditReadResult:
    """Read only the caller's tenant events after an explicit audit.read check."""
    if not isinstance(session, Session):
        raise ValueError("a SQLAlchemy session is required")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")
    if isinstance(offset, bool) or not isinstance(offset, int) or not 0 <= offset <= 1000000:
        raise ValueError("offset must be a non-negative integer no greater than 1000000")

    decision = authorize_admin_action(
        principal,
        tenant_id=principal.tenant_id,
        permission="audit.read",
    )
    if not decision.allowed:
        return ResearchAuditReadResult(False, decision.reason)

    records = session.scalars(
        select(AIResearchExperimentAudit)
        .where(AIResearchExperimentAudit.tenant_id == principal.tenant_id)
        .order_by(
            AIResearchExperimentAudit.created_at.desc(),
            AIResearchExperimentAudit.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    ).all()

    return ResearchAuditReadResult(
        True,
        "authorized",
        tuple(
            ResearchAuditEventView(
                id=record.id,
                experiment_id=record.experiment_id,
                action=record.action,
                report_sha256=record.report_sha256,
                actor_ref=record.actor_ref,
                created_at=record.created_at,
            )
            for record in records
        ),
    )


__all__ = [
    "ResearchAuditEventView",
    "ResearchAuditReadResult",
    "list_research_audit_as_admin",
]
