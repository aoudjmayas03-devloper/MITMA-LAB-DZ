from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.persistence import Asset, Base, SecurityEvent, Sensor, Tenant


def setup_db():
    engine = create_engine("sqlite+pysqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    return engine


def seed_tenant(session, name, asset_ref="router-01"):
    tenant = Tenant(id=uuid4(), name=name)
    sensor = Sensor(id=uuid4(), tenant_id=tenant.id, label=f"{name} sensor")
    asset = Asset(tenant_id=tenant.id, asset_ref=asset_ref, label="Router")
    session.add_all([tenant, sensor, asset])
    session.flush()
    return tenant, sensor


def make_event(tenant, sensor, external_id=None):
    now = datetime.now(timezone.utc)
    return SecurityEvent(
        tenant_id=tenant.id,
        sensor_id=sensor.id,
        asset_ref="router-01",
        external_event_id=external_id or uuid4(),
        event_family="arp_identity_change",
        observed_at=now,
        received_at=now,
        change_observed=True,
        trusted_baseline_available=True,
    )


def test_schema_creates_all_tenant_scoped_tables():
    engine = setup_db()
    assert set(Base.metadata.tables) >= {
        "tenants", "sensors", "assets", "security_events", "audit_records"
    }
    engine.dispose()


def test_event_retry_is_unique_within_tenant():
    engine = setup_db()
    with Session(engine) as session:
        tenant, sensor = seed_tenant(session, "Tenant A")
        event_id = uuid4()
        session.add(make_event(tenant, sensor, event_id))
        session.commit()
        session.add(make_event(tenant, sensor, event_id))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
    engine.dispose()


def test_same_external_event_id_is_allowed_in_different_tenants():
    engine = setup_db()
    with Session(engine) as session:
        tenant_a, sensor_a = seed_tenant(session, "Tenant A")
        tenant_b, sensor_b = seed_tenant(session, "Tenant B")
        shared_external_id = uuid4()
        session.add_all([
            make_event(tenant_a, sensor_a, shared_external_id),
            make_event(tenant_b, sensor_b, shared_external_id),
        ])
        session.commit()
    engine.dispose()

def test_event_cannot_reference_sensor_from_another_tenant():
    engine = setup_db()
    with Session(engine) as session:
        tenant_a, sensor_a = seed_tenant(session, "Tenant A")
        tenant_b, _sensor_b = seed_tenant(session, "Tenant B")
        invalid_event = make_event(tenant_b, sensor_a)
        session.add(invalid_event)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
    engine.dispose()


def test_event_cannot_reference_asset_from_another_tenant():
    engine = setup_db()
    with Session(engine) as session:
        tenant_a, sensor_a = seed_tenant(session, "Tenant A")
        tenant_b, _sensor_b = seed_tenant(session, "Tenant B", asset_ref="server-b")
        invalid_event = make_event(tenant_a, sensor_a)
        invalid_event.asset_ref = "server-b"
        session.add(invalid_event)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
    engine.dispose()
