from app.ai_threat_coverage import (
    THREAT_COVERAGE,
    get_threat_coverage,
    summarize_threat_coverage,
)


def test_catalogue_covers_ten_distinct_defensive_threat_families():
    coverage = get_threat_coverage()
    assert len(coverage) == 10
    assert len({item.threat_id for item in coverage}) == 10
    assert len({item.name for item in coverage}) == 10


def test_only_five_families_are_currently_synthetic_prototypes():
    summary = summarize_threat_coverage()
    assert summary == {
        "total": 10,
        "synthetic_prototype": 5,
        "planned": 5,
    }


def test_prototype_entries_reference_existing_synthetic_scenarios():
    prototype_scenarios = {
        item.synthetic_scenario
        for item in THREAT_COVERAGE
        if item.status == "synthetic_prototype"
    }
    assert prototype_scenarios == {
        "arp_identity_change",
        "unexpected_dhcp_server",
        "dns_resolver_change",
        "unknown_wifi_access_point",
        "certificate_validation_failure",
    }


def test_planned_entries_do_not_claim_a_synthetic_detector():
    planned = [item for item in THREAT_COVERAGE if item.status == "planned"]
    assert len(planned) == 5
    assert all(item.synthetic_scenario is None for item in planned)
    assert all(item.required_defensive_evidence for item in planned)
    assert all(item.limitation for item in planned)
