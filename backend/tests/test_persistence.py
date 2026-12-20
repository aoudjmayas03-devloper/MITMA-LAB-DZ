from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.persistence import Asset, Base, SecurityEvent, Sensor, Tenant


def setup_db():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine


def test_schema_creates_all_tenant_scoped_tables():
    engine = setup_db()
    assert set(Base.metadata.tables) >= {
        "tenants", "sensors", "assets", "security_events", "audit_records"
    }
    engine.dispose()


def test_event_retry_is_unique_within_tenant():
    engine = setup_db()
    now = datetime.now(timezone.utc)
    tenant_id, sensor_id = uuid4(), uuid4()
    event_id = uuid4()
    with Session(engine) as session:
        session.add(Tenant(id=tenant_id, name="Tenant A"))
        session.flush()
        session.add(Sensor(id=sensor_id, tenant_id=tenant_id, label="Sensor A"))
        session.add(Asset(tenant_id=tenant_id, asset_ref="router-01", label="Router"))
        session.flush()
        event = SecurityEvent(
            tenant_id=tenant_id,
            sensor_id=sensor_id,
            asset_ref="router-01",
            external_event_id=event_id,
            event_family="arp_identity_change",
            observed_at=now,
            received_at=now,
            change_observed=True,
            trusted_baseline_available=True,
        )
        session.add(event)
        session.commit()
        session.add(SecurityEvent(
            tenant_id=tenant_id,
            sensor_id=sensor_id,
            asset_ref="router-01",
            external_event_id=event_id,
            event_family="arp_identity_change",
            observed_at=now,
            received_at=now,
            change_observed=True,
            trusted_baseline_available=True,
        ))
        try:
            session.commit()
            assert False, "duplicate event should be rejected"
        except IntegrityError:
            session.rollback()
    engine.dispose()
