from dataclasses import replace

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.ai_experiment_persistence import (
    compare_persisted_experiments,
    load_verified_experiment,
    persist_verified_experiment,
)
from app.ai_report_export import export_research_report
from app.persistence import AIResearchExperiment, Base, Tenant
from test_ai_report_export import build_report


def make_engine():
    engine = create_engine("sqlite+pysqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    return engine


def exported():
    return export_research_report(build_report())


def test_persistent_experiment_round_trip_verifies_digest():
    engine = make_engine()
    with Session(engine) as session:
        record = persist_verified_experiment(
            session,
            experiment_id="persistent-001",
            exported_report=exported(),
            recorded_by_ref="reviewer-ref-1",
        )
        session.commit()
        loaded, report = load_verified_experiment(
            session, experiment_id="persistent-001"
        )
        assert loaded.id == record.id
        assert loaded.report_sha256 == record.report_sha256
        assert report["operationally_validated"] is False
    engine.dispose()


def test_persistent_experiment_rejects_duplicate_id_and_digest():
    engine = make_engine()
    with Session(engine) as session:
        item = exported()
        persist_verified_experiment(
            session, experiment_id="persistent-001",
            exported_report=item, recorded_by_ref="reviewer-ref-1",
        )
        session.commit()
        with pytest.raises(ValueError, match="already registered"):
            persist_verified_experiment(
                session, experiment_id="persistent-001",
                exported_report=exported(), recorded_by_ref="reviewer-ref-2",
            )
        with pytest.raises(ValueError, match="already registered"):
            persist_verified_experiment(
                session, experiment_id="persistent-002",
                exported_report=item, recorded_by_ref="reviewer-ref-2",
            )
    engine.dispose()


def test_persistent_experiment_rejects_orm_update_and_delete():
    engine = make_engine()
    with Session(engine) as session:
        record = persist_verified_experiment(
            session, experiment_id="persistent-001",
            exported_report=exported(), recorded_by_ref="reviewer-ref-1",
        )
        session.commit()
        record.recorded_by_ref = "changed"
        with pytest.raises(ValueError, match="append-only"):
            session.flush()
        session.rollback()
        record = session.get(AIResearchExperiment, record.id)
        session.delete(record)
        with pytest.raises(ValueError, match="append-only"):
            session.flush()
        session.rollback()
    engine.dispose()


def test_persistent_experiment_detects_database_digest_tampering():
    engine = make_engine()
    with Session(engine) as session:
        record = persist_verified_experiment(
            session, experiment_id="persistent-001",
            exported_report=exported(), recorded_by_ref="reviewer-ref-1",
        )
        session.commit()
        record_id = record.id
        session.execute(
            AIResearchExperiment.__table__.update()
            .where(AIResearchExperiment.id == record_id)
            .values(report_sha256="0" * 64)
        )
        session.commit()
        with pytest.raises(ValueError, match="digest"):
            load_verified_experiment(session, experiment_id="persistent-001")
    engine.dispose()


def test_persistent_experiment_rejects_invalid_actor_and_id():
    engine = make_engine()
    with Session(engine) as session:
        with pytest.raises(ValueError, match="experiment_id"):
            persist_verified_experiment(
                session, experiment_id=" " , exported_report=exported(),
                recorded_by_ref="reviewer-ref-1",
            )
        with pytest.raises(ValueError, match="recorded_by_ref"):
            persist_verified_experiment(
                session, experiment_id="persistent-001", exported_report=exported(),
                recorded_by_ref=" ",
            )
    engine.dispose()



def test_persisted_experiment_comparison_uses_verified_shared_holdout():
    engine = make_engine()
    with Session(engine) as session:
        first_report = build_report()
        second_report = replace(first_report, algorithm_id="logistic-baseline-v2")
        persist_verified_experiment(
            session, experiment_id="persistent-a",
            exported_report=export_research_report(first_report),
            recorded_by_ref="reviewer-a",
        )
        persist_verified_experiment(
            session, experiment_id="persistent-b",
            exported_report=export_research_report(second_report),
            recorded_by_ref="reviewer-b",
        )
        session.commit()
        comparison = compare_persisted_experiments(
            session,
            first_experiment_id="persistent-a",
            second_experiment_id="persistent-b",
        )
        assert comparison.dataset_id == first_report.dataset_id
        assert comparison.shared_split_fingerprint == first_report.split_fingerprint
        assert len(comparison.metric_deltas) == 10
        assert all(delta == 0.0 for _metric, delta in comparison.metric_deltas)
    engine.dispose()


def test_persisted_experiment_comparison_rejects_different_dataset():
    engine = make_engine()
    with Session(engine) as session:
        first_report = build_report()
        second_report = replace(first_report, dataset_id="different-dataset")
        persist_verified_experiment(
            session, experiment_id="persistent-a",
            exported_report=export_research_report(first_report),
            recorded_by_ref="reviewer-a",
        )
        persist_verified_experiment(
            session, experiment_id="persistent-b",
            exported_report=export_research_report(second_report),
            recorded_by_ref="reviewer-b",
        )
        session.commit()
        with pytest.raises(ValueError, match="holdout context"):
            compare_persisted_experiments(
                session,
                first_experiment_id="persistent-a",
                second_experiment_id="persistent-b",
            )
    engine.dispose()
