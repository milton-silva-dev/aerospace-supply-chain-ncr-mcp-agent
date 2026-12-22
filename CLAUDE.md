# CLAUDE.md — Aerospace Supply Chain & Quality NCR MCP Agent

## Missão do Projeto
Sistema AI-native para auditoria automatizada de Relatórios de Não-Conformidade (NCRs), certificação de materiais aeronáuticos (AS9100 / CoC) e análise de risco em cadeia de suprimentos aeroespacial, expondo ferramentas padronizadas via MCP (Model Context Protocol).

## Arquitetura & Princípios de Engenharia
1. **Deterministic-First + Agentic Synthesis:** Cálculos de tolerância dimensional, vencimento de certificação de fornecedores e criticidade de lote devem ser 100% determinísticos em Python/SQL antes de qualquer diagnóstico semântico por LLM.
2. **Rastreabilidade & Governança (AS9100 / NIST AI RMF):** Toda decisão crítica (quarentena de lote ou bloqueio de fornecedor) exige trilha auditável e flag de revisão humana (`human_signoff_required = True`).
3. **MCP Server:** Expor ferramentas limpas e bem tipadas (`audit_lot_ncr`, `check_supplier_compliance`, `get_supply_chain_risk_summary`) em `mcp_aerospace_server.py`.

## Estrutura de Arquivos Esperada
- `aerospace_ncr_engine.py`: Motor determinístico de auditoria de lotes, tolerâncias e CoC + gerador do banco SQLite (`data/aerospace_quality.db`), relatório JSON (`data/ncr_audit_report.json`) e painel executivo (`painel_qualidade_aeroespacial.html`).
- `mcp_aerospace_server.py`: Servidor MCP em Python puro (JSON-RPC stdio) expondo as ferramentas para o Claude Code e orquestradores externos.
- `tests/test_ncr_engine.py`: Suíte de testes automatizados com `pytest`.
- `.github/workflows/ci.yml`: Pipeline CI/CD executando auditoria e `pytest`.
- `README.md`: Documentação técnica completa.

## Comandos de Validação
- `python aerospace_ncr_engine.py`
- `pytest -v`
