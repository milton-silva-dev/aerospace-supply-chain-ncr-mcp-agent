# Aerospace Supply Chain & Quality NCR MCP Agent

Sistema de auditoria determinística de lotes aeroespaciais, CoC/AS9100 e recorrência de NCRs, com servidor MCP JSON-RPC puro em stdio.

## Arquitetura

- `aerospace_ncr_engine.py`: dados realistas, motor determinístico, SQLite, relatório JSON e dashboard HTML.
- `mcp_aerospace_server.py`: servidor JSON-RPC/MCP mínimo em Python puro.
- `tests/test_ncr_engine.py`: testes de tolerância, certificado, recorrência e artefatos.
- `.github/workflows/ci.yml`: execução da auditoria e da suíte pytest.

## Dados auditados

O projeto contém oito lotes:

| Lote | Componente | Fornecedor |
|---|---|---|
| LOT-2601-FS | Painel de fuselagem | AeroAluminio Brasil |
| LOT-2602-HA | Atuador hidráulico | HydroActuate SA |
| LOT-2603-AV | Módulo aviônico | Avionics Prime |
| LOT-2604-TI | Fixador de titânio | TitanFast Aerospace |
| LOT-2605-FS | Longarina estrutural | AeroAluminio Brasil |
| LOT-2606-HA | Válvula servo-hidráulica | HydroActuate SA |
| LOT-2607-AV | Unidade aviônica | Avionics Prime |
| LOT-2608-TI | Perno de titânio | TitanFast Aerospace |

## Regras determinísticas

1. Dimensional: desvio absoluto deve ser menor ou igual à tolerância do lote.
2. CoC: status deve ser `valid` e a validade deve ser igual ou posterior à data de auditoria.
3. AS9100: o fornecedor deve estar `certified`.
4. Recorrência: três ou mais NCRs nos últimos 12 meses bloqueiam o fornecedor.
5. Qualquer bloqueio, quarentena ou NCR recorrente exige `human_signoff_required = true`.

## Instalação e execução

Requisitos: Python 3.11 ou superior.

```bash
python aerospace_ncr_engine.py
pytest -v
```

## Artefatos gerados

- Banco SQLite: `data/aerospace_quality.db`
- Relatório: `data/ncr_audit_report.json`
- Dashboard escuro: `painel_qualidade_aeroespacial.html`

O dashboard pode ser aberto diretamente no navegador.

## Servidor MCP

O servidor usa stdin/stdout, uma mensagem JSON-RPC 2.0 por linha:

```bash
python mcp_aerospace_server.py
```

Métodos suportados:

- `initialize`
- `ping`
- `tools/list`
- `tools/call`

Ferramentas disponíveis:

- `audit_lot_ncr`: audita um `lot_id` determinístico.
- `check_supplier_compliance`: consolida conformidade do fornecedor.
- `get_supply_chain_risk_summary`: fornece totais de aprovação, rejeição, quarentena e bloqueio.

Exemplo de chamada:

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"audit_lot_ncr","arguments":{"lot_id":"LOT-2602-HA","audit_date":"2026-12-22"}}}
```

## Governança

Todas as decisões críticas incluem trilha auditável com `rule_set`, método determinístico e flag explícita de revisão humana. A ferramenta não substitui aprovação formal de qualidade ou engenharia.
