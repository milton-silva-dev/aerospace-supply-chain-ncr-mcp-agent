"""Deterministic aerospace lot quality and supply-chain audit engine."""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from pathlib import Path
from typing import Iterable


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "aerospace_quality.db"
REPORT_PATH = DATA_DIR / "ncr_audit_report.json"
DASHBOARD_PATH = BASE_DIR / "painel_qualidade_aeroespacial.html"


LOTS = [
    {
        "lot_id": "LOT-2601-FS", "component": "Painel de fuselagem", "supplier": "AeroAluminio Brasil",
        "part_number": "FSH-2210-A", "nominal_mm": 12.500, "measured_mm": 12.506,
        "tolerance_mm": 0.010, "coc_status": "valid", "coc_expiry": "2027-03-31",
        "as9100_status": "certified", "ncr_count_12m": 1, "criticality": "high",
    },
    {
        "lot_id": "LOT-2602-HA", "component": "Atuador hidraulico", "supplier": "HydroActuate SA",
        "part_number": "ACT-440-B", "nominal_mm": 35.000, "measured_mm": 35.018,
        "tolerance_mm": 0.015, "coc_status": "valid", "coc_expiry": "2027-08-15",
        "as9100_status": "certified", "ncr_count_12m": 4, "criticality": "critical",
    },
    {
        "lot_id": "LOT-2603-AV", "component": "Modulo aviônico", "supplier": "Avionics Prime",
        "part_number": "AVX-7900-C", "nominal_mm": 80.000, "measured_mm": 80.000,
        "tolerance_mm": 0.050, "coc_status": "expired", "coc_expiry": "2026-10-31",
        "as9100_status": "certified", "ncr_count_12m": 2, "criticality": "critical",
    },
    {
        "lot_id": "LOT-2604-TI", "component": "Fixador de titanio", "supplier": "TitanFast Aerospace",
        "part_number": "TFX-M8-4", "nominal_mm": 8.000, "measured_mm": 8.003,
        "tolerance_mm": 0.005, "coc_status": "valid", "coc_expiry": "2028-01-20",
        "as9100_status": "certified", "ncr_count_12m": 0, "criticality": "high",
    },
    {
        "lot_id": "LOT-2605-FS", "component": "Longarina estrutural", "supplier": "AeroAluminio Brasil",
        "part_number": "LON-6100-D", "nominal_mm": 45.250, "measured_mm": 45.270,
        "tolerance_mm": 0.010, "coc_status": "valid", "coc_expiry": "2027-03-31",
        "as9100_status": "certified", "ncr_count_12m": 3, "criticality": "high",
    },
    {
        "lot_id": "LOT-2606-HA", "component": "Valvula servo-hidraulica", "supplier": "HydroActuate SA",
        "part_number": "HSV-205-A", "nominal_mm": 22.500, "measured_mm": 22.507,
        "tolerance_mm": 0.010, "coc_status": "valid", "coc_expiry": "2027-08-15",
        "as9100_status": "certified", "ncr_count_12m": 4, "criticality": "critical",
    },
    {
        "lot_id": "LOT-2607-AV", "component": "Unidade de processamento aviônico", "supplier": "Avionics Prime",
        "part_number": "CPU-5100-X", "nominal_mm": 105.000, "measured_mm": 105.004,
        "tolerance_mm": 0.020, "coc_status": "missing", "coc_expiry": "2026-12-31",
        "as9100_status": "certified", "ncr_count_12m": 2, "criticality": "critical",
    },
    {
        "lot_id": "LOT-2608-TI", "component": "Perno de titanio", "supplier": "TitanFast Aerospace",
        "part_number": "PIN-TI-12", "nominal_mm": 12.000, "measured_mm": 12.012,
        "tolerance_mm": 0.020, "coc_status": "valid", "coc_expiry": "2028-01-20",
        "as9100_status": "suspended", "ncr_count_12m": 1, "criticality": "high",
    },
]


def audit_lot(lot: dict, audit_date: date | str | None = None) -> dict:
    """Apply deterministic dimensional, CoC, AS9100 and recurrence checks."""
    if audit_date is None:
        audit_date = date.today()
    elif isinstance(audit_date, str):
        audit_date = date.fromisoformat(audit_date)

    deviation = abs(float(lot["measured_mm"]) - float(lot["nominal_mm"]))
    tolerance = float(lot["tolerance_mm"])
    dimensional_pass = deviation <= tolerance

    expiry = date.fromisoformat(lot["coc_expiry"])
    coc_pass = lot["coc_status"].lower() == "valid" and expiry >= audit_date
    as9100_pass = lot["as9100_status"].lower() == "certified"
    recurrence_pass = int(lot["ncr_count_12m"]) < 3

    checks = {
        "dimensional": dimensional_pass,
        "coc": coc_pass,
        "as9100": as9100_pass,
        "recurrence": recurrence_pass,
    }
    failed = [name for name, passed in checks.items() if not passed]
    quarantine_required = not dimensional_pass or not coc_pass or not as9100_pass
    supplier_block_required = not coc_pass or not as9100_pass or not recurrence_pass
    human_signoff_required = quarantine_required or supplier_block_required or not recurrence_pass

    if supplier_block_required:
        disposition = "BLOQUEAR_FORNECEDOR"
        status = "reprovado"
    elif quarantine_required:
        disposition = "QUARENTENA_LOTE"
        status = "reprovado"
    else:
        disposition = "LIBERAR_LOTE"
        status = "aprovado"

    weights = {"dimensional": 25, "coc": 30, "as9100": 25, "recurrence": 20}
    risk_score = sum(weights[name] for name in failed)
    return {
        **lot,
        "audit_date": audit_date.isoformat(),
        "deviation_mm": round(deviation, 6),
        "checks": checks,
        "failed_checks": failed,
        "risk_score": risk_score,
        "status": status,
        "disposition": disposition,
        "quarantine_required": quarantine_required,
        "supplier_block_required": supplier_block_required,
        "human_signoff_required": human_signoff_required,
        "traceability": {
            "rule_set": "AS9100-Deterministic-v1",
            "audit_method": "calculo_python_sql",
            "human_signoff_required": human_signoff_required,
        },
    }


def audit_all(lots: Iterable[dict] = LOTS, audit_date: date | str | None = None) -> list[dict]:
    return [audit_lot(lot, audit_date) for lot in lots]


def check_supplier_compliance(supplier: str, results: Iterable[dict]) -> dict:
    supplier_results = [result for result in results if result["supplier"] == supplier]
    if not supplier_results:
        return {
            "supplier": supplier, "status": "fornecedor_nao_encontrado",
            "lot_count": 0, "human_signoff_required": True,
        }
    failed = [result for result in supplier_results if result["status"] == "reprovado"]
    as9100_ok = all(result["checks"]["as9100"] for result in supplier_results)
    coc_ok = all(result["checks"]["coc"] for result in supplier_results)
    recurring_ncr = max(int(result["ncr_count_12m"]) for result in supplier_results)
    blocked = not coc_ok or not as9100_ok or recurring_ncr >= 3
    return {
        "supplier": supplier,
        "status": "bloqueado" if blocked else "conforme",
        "lot_count": len(supplier_results),
        "failed_lot_count": len(failed),
        "coc_valid": coc_ok,
        "as9100_certified": as9100_ok,
        "ncr_count_12m_max": recurring_ncr,
        "supplier_block_required": blocked,
        "human_signoff_required": blocked,
    }


def get_supply_chain_risk_summary(results: Iterable[dict]) -> dict:
    results = list(results)
    quarantined = sum(result["quarantine_required"] for result in results)
    blocked_suppliers = sorted({
        result["supplier"] for result in results if result["supplier_block_required"]
    })
    return {
        "lot_count": len(results),
        "approved": sum(result["status"] == "aprovado" for result in results),
        "rejected": sum(result["status"] == "reprovado" for result in results),
        "quarantine_count": quarantined,
        "blocked_suppliers": blocked_suppliers,
        "blocked_supplier_count": len(blocked_suppliers),
        "average_risk_score": round(
            sum(result["risk_score"] for result in results) / len(results), 2
        ) if results else 0.0,
        "human_signoff_required": any(result["human_signoff_required"] for result in results),
    }


def initialize_database(results: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as connection:
        connection.executescript(
            """
            DROP TABLE IF EXISTS audit_results;
            DROP TABLE IF EXISTS lots;
            DROP TABLE IF EXISTS suppliers;

            CREATE TABLE suppliers (
                supplier TEXT PRIMARY KEY,
                coc_valid INTEGER NOT NULL,
                as9100_certified INTEGER NOT NULL,
                ncr_count_12m_max INTEGER NOT NULL,
                block_required INTEGER NOT NULL
            );

            CREATE TABLE lots (
                lot_id TEXT PRIMARY KEY,
                component TEXT NOT NULL,
                supplier TEXT NOT NULL,
                part_number TEXT NOT NULL,
                nominal_mm REAL NOT NULL,
                measured_mm REAL NOT NULL,
                tolerance_mm REAL NOT NULL,
                coc_status TEXT NOT NULL,
                coc_expiry TEXT NOT NULL,
                as9100_status TEXT NOT NULL,
                ncr_count_12m INTEGER NOT NULL,
                criticality TEXT NOT NULL
            );

            CREATE TABLE audit_results (
                lot_id TEXT PRIMARY KEY,
                audit_date TEXT NOT NULL,
                deviation_mm REAL NOT NULL,
                risk_score INTEGER NOT NULL,
                status TEXT NOT NULL,
                disposition TEXT NOT NULL,
                quarantine_required INTEGER NOT NULL,
                supplier_block_required INTEGER NOT NULL,
                human_signoff_required INTEGER NOT NULL,
                failed_checks TEXT NOT NULL,
                FOREIGN KEY(lot_id) REFERENCES lots(lot_id)
            );
            """
        )
        for lot in LOTS:
            connection.execute(
                """INSERT INTO lots VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                tuple(lot[key] for key in (
                    "lot_id", "component", "supplier", "part_number", "nominal_mm",
                    "measured_mm", "tolerance_mm", "coc_status", "coc_expiry",
                    "as9100_status", "ncr_count_12m", "criticality",
                )),
            )
        suppliers = sorted({result["supplier"] for result in results})
        for supplier in suppliers:
            compliance = check_supplier_compliance(supplier, results)
            connection.execute(
                "INSERT INTO suppliers VALUES (?, ?, ?, ?, ?)",
                (
                    supplier,
                    int(compliance["coc_valid"]),
                    int(compliance["as9100_certified"]),
                    compliance["ncr_count_12m_max"],
                    int(compliance["supplier_block_required"]),
                ),
            )
        for result in results:
            connection.execute(
                "INSERT INTO audit_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    result["lot_id"], result["audit_date"], result["deviation_mm"],
                    result["risk_score"], result["status"], result["disposition"],
                    int(result["quarantine_required"]),
                    int(result["supplier_block_required"]),
                    int(result["human_signoff_required"]),
                    json.dumps(result["failed_checks"], ensure_ascii=False),
                ),
            )


def render_dashboard(report: dict) -> str:
    cards = ""
    for lot in report["lots"]:
        state = "pass" if lot["status"] == "aprovado" else "fail"
        failed = ", ".join(lot["failed_checks"]) if lot["failed_checks"] else "Nenhum"
        cards += f"""
        <article class="card {state}">
          <div class="card-head"><span>{lot["lot_id"]}</span><strong>{lot["status"].upper()}</strong></div>
          <h2>{lot["component"]}</h2>
          <p>{lot["supplier"]} · {lot["criticality"].upper()}</p>
          <div class="metrics">
            <div><small>Risco</small><b>{lot["risk_score"]}</b></div>
            <div><small>Desvio</small><b>{lot["deviation_mm"]} mm</b></div>
            <div><small>NCR 12m</small><b>{lot["ncr_count_12m"]}</b></div>
          </div>
          <p class="disposition">{lot["disposition"]}</p>
          <small>Falhas: {failed}</small>
        </article>"""

    summary = report["summary"]
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Painel de Qualidade Aeroespacial</title>
<style>
body {{ margin:0; background:#0b1120; color:#e5e7eb; font-family:Segoe UI,Arial,sans-serif; }}
header {{ padding:24px 32px; border-bottom:1px solid #26324a; background:#111827; }} h1 {{ margin:0; font-size:24px; }} header p {{ color:#94a3b8; }}
.summary {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; padding:24px 32px 8px; }}
.kpi {{ background:#151f31; border:1px solid #26324a; border-radius:10px; padding:16px; }} .kpi b {{ display:block; font-size:28px; color:#38bdf8; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:16px; padding:24px 32px 40px; }}
.card {{ background:#151f31; border:1px solid #26324a; border-radius:12px; padding:18px; }} .card.fail {{ border-left:4px solid #ef4444; }} .card.pass {{ border-left:4px solid #22c55e; }}
.card-head {{ display:flex; justify-content:space-between; font-size:12px; color:#94a3b8; }} .card-head strong {{ color:#22c55e; }} .card.fail .card-head strong {{ color:#ef4444; }}
.card h2 {{ font-size:17px; margin:12px 0 4px; }} .card p {{ color:#94a3b8; }} .metrics {{ display:flex; gap:20px; border-top:1px solid #26324a; border-bottom:1px solid #26324a; padding:10px 0; }}
.metrics small {{ display:block; color:#94a3b8; }} .disposition {{ color:#fbbf24 !important; font-weight:700; }}
</style></head><body>
<header><h1>Painel de Qualidade Aeroespacial</h1><p>Auditoria determinística AS9100 / CoC · {report["generated_at"]}</p></header>
<section class="summary">
<div class="kpi"><small>Lotes auditados</small><b>{summary["lot_count"]}</b></div>
<div class="kpi"><small>Aprovados</small><b>{summary["approved"]}</b></div>
<div class="kpi"><small>Reprovados</small><b>{summary["rejected"]}</b></div>
<div class="kpi"><small>Quarentenas</small><b>{summary["quarantine_count"]}</b></div>
<div class="kpi"><small>Risco médio</small><b>{summary["average_risk_score"]}</b></div>
</section><section class="grid">{cards}</section></body></html>"""


def generate_artifacts(audit_date: date | str | None = None) -> dict:
    results = audit_all(LOTS, audit_date)
    report = {
        "generated_at": date.today().isoformat() if audit_date is None else str(audit_date),
        "rule_set": "AS9100-Deterministic-v1",
        "lots": results,
        "summary": get_supply_chain_risk_summary(results),
    }
    initialize_database(results)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    DASHBOARD_PATH.write_text(render_dashboard(report), encoding="utf-8")
    return report


def main() -> None:
    report = generate_artifacts()
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
    print(f"SQLite: {DB_PATH}")
    print(f"Relatorio: {REPORT_PATH}")
    print(f"Dashboard: {DASHBOARD_PATH}")


if __name__ == "__main__":
    main()
