import sqlite3
from datetime import date
from pathlib import Path

import pytest

from aerospace_ncr_engine import (
    LOTS,
    audit_all,
    audit_lot,
    check_supplier_compliance,
    generate_artifacts,
    get_supply_chain_risk_summary,
)


@pytest.fixture
def audit_date():
    return date(2026, 12, 22)


def test_exactly_eight_realistic_lots():
    assert len(LOTS) == 8
    assert len({lot["lot_id"] for lot in LOTS}) == 8
    assert any("fuselagem" in lot["component"].lower() for lot in LOTS)
    assert any("hidraul" in lot["component"].lower() for lot in LOTS)
    assert any("aviônico" in lot["component"].lower() for lot in LOTS)
    assert any("titanio" in lot["component"].lower() or "titanio" in lot["part_number"].lower() for lot in LOTS)


def test_dimension_within_tolerance_passes(audit_date):
    result = audit_lot(LOTS[0], audit_date)
    assert result["checks"]["dimensional"] is True


def test_dimension_outside_tolerance_is_rejected(audit_date):
    result = audit_lot(LOTS[4], audit_date)
    assert result["checks"]["dimensional"] is False
    assert result["quarantine_required"] is True


def test_expired_and_missing_coc_fail(audit_date):
    results = audit_all(LOTS, audit_date)
    by_id = {result["lot_id"]: result for result in results}
    assert by_id["LOT-2603-AV"]["checks"]["coc"] is False
    assert by_id["LOT-2607-AV"]["checks"]["coc"] is False


def test_repeated_ncr_flags_supplier_block(audit_date):
    result = audit_lot(LOTS[1], audit_date)
    assert result["checks"]["recurrence"] is False
    assert result["supplier_block_required"] is True
    assert result["human_signoff_required"] is True


def test_supplier_compliance_lookup(audit_date):
    results = audit_all(LOTS, audit_date)
    compliance = check_supplier_compliance("HydroActuate SA", results)
    assert compliance["lot_count"] == 2
    assert compliance["status"] == "bloqueado"
    assert compliance["ncr_count_12m_max"] == 4


def test_summary_is_complete(audit_date):
    results = audit_all(LOTS, audit_date)
    summary = get_supply_chain_risk_summary(results)
    assert summary["lot_count"] == 8
    assert summary["approved"] + summary["rejected"] == 8
    assert summary["human_signoff_required"] is True


def test_artifacts_and_database_are_generated(audit_date):
    report = generate_artifacts(audit_date)
    base = Path(__file__).resolve().parents[1]
    db_path = base / "data" / "aerospace_quality.db"
    report_path = base / "data" / "ncr_audit_report.json"
    dashboard_path = base / "painel_qualidade_aeroespacial.html"

    assert report_path.exists()
    assert dashboard_path.exists()
    assert len(report["lots"]) == 8
    with sqlite3.connect(db_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM lots").fetchone()[0] == 8
        assert connection.execute("SELECT COUNT(*) FROM audit_results").fetchone()[0] == 8
        assert connection.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] == 4
