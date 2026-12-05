---
name: erp-backend-feature
description: Add or modify backend features of the local store ERP (FastAPI + SQLAlchemy 2.0 + SQLite in backend/app). Use when creating or changing API endpoints, models/tables, Pydantic schemas, business rules, reports, or backend tests. Triggers (EN/PT): new endpoint, new table/column, sales/purchase/stock/finance rule, report, API, migration, pytest; "novo endpoint", "nova tabela", "nova coluna", "campo no produto", "regra de venda", "relatório", "backup", "backend".
---

# Backend do ERP Loja

## Visão geral

API FastAPI em `backend/app` com SQLite em `backend/data/erp.db`. Todas as rotas ficam sob `/api`. Mensagens de erro em português. Não há Alembic: `main.py` cria tabelas e aplica `ALTER TABLE` leve.

## Mapa dos arquivos

| Arquivo | Papel |
|---|---|
| `backend/app/main.py` | `create_all`, migrações leves (`ALTER TABLE`), registro dos routers, CORS |
| `backend/app/database.py` | `Base`, engine, `get_db`, `DATA_DIR`; aceita `ERP_DATABASE_URL` |
| `backend/app/models/*.py` | modelos SQLAlchemy 2.0 (`Mapped`/`mapped_column`) |
| `backend/app/models/__init__.py` | importa todos os modelos — **sem isso a tabela não é criada** |
| `backend/app/schemas/*.py` | Pydantic v2 (`BaseModel`, `Field`, `ConfigDict(from_attributes=True)`) |
| `backend/app/routers/*.py` | rotas por domínio; `operations.py` concentra vendas/compras/estoque/financeiro/relatórios |
| `backend/app/dependencies.py` | `get_current_user` (401) e `require_admin` (403) |
| `backend/tests/conftest.py` | banco temporário isolado + fixtures `client`, `admin_headers`, `make_product`, `make_customer`, `make_supplier` |
| `backend/tests/test_*.py` | um arquivo por domínio |

## Fluxo para criar uma funcionalidade

1. **Leia só o necessário** (economia de contexto): um model parecido em `models/`, um schema parecido em `schemas/` e o router do domínio (ex.: `routers/products.py`, 27 linhas). Só leia `operations.py` inteiro se a mudança for lá.
2. **Modelo** em `backend/app/models/<dominio>.py`, padrão de `models/product.py`.
3. **Registre o modelo** em `backend/app/models/__init__.py`.
4. **Schemas** em `backend/app/schemas/<dominio>.py`, padrão de `schemas/product.py`.
5. **Router** em `backend/app/routers/<dominio>.py` (ou dentro de `operations.py` para operação pequena):
   - `APIRouter(prefix="/api/<rota>", tags=["..."])`
   - dependências `db: Session = Depends(get_db)` e `user: User = Depends(get_current_user)` (admin: `require_admin`)
   - `status_code=201` na criação; listas com `order_by` e `limit`
   - erros: `raise HTTPException(404, 'Mensagem em português.')`
   - trate `unique` com `try/except` + `db.rollback()` → 409 (padrão de `person_routes` em `operations.py`)
6. **Registre o router** em `main.py` na linha que já encadeia `app.include_router(...)`.
7. **Testes** em `backend/tests/test_<dominio>.py` usando as fixtures (veja `references/patterns.md`).
8. **Verifique**: `bash .qoder/skills/erp-verify/scripts/check.sh`.

Templates prontos para copiar: `references/patterns.md`.

## Tabela nova x tabela existente

- **Nova tabela**: `Base.metadata.create_all(bind=engine)` em `main.py` cria no próximo start.
- **Nova coluna em tabela existente**: adicione bloco `ALTER TABLE ... ADD COLUMN ... DEFAULT ...` no `with engine.begin() as conn:` de `main.py`, seguindo o padrão das colunas `fee_amount`, `total_cost`, `profit`.

## Regras de negócio que não podem quebrar

- **Venda** (`create_sale`): reserva estoque por produto considerando itens duplicados; baixa `stock_quantity`; grava `unit_cost` no item; `profit = total - custo - taxa`; cria receita paga (`source_type='sale'`) e, se houver taxa, despesa paga (`source_type='sale_fee'`).
- **Compra** (`create_purchase`): soma estoque; atualiza `product.cost_price` com o último custo unitário; cria despesa pendente (`source_type='purchase'`).
- `FinancialEntry.source_type` preenchido **não** pode ser excluída via `DELETE /api/finance/{id}`.
- **Datas**: SQLite grava UTC; em filtros de "hoje"/período use `func.date(col, 'localtime')` / `func.strftime(fmt, col, 'localtime')` (padrão em `summary` e `sales_series`).
- Documento vazio de cliente/fornecedor deve virar `NULL` (evita conflito de `unique`).

## Guardrails

- Nunca rode testes, servidores ou scripts apontando para `backend/data/erp.db` (dados reais do cliente).
- Não adicione dependências sem necessidade (stack: FastAPI, SQLAlchemy 2, Pydantic 2, PyJWT, pwdlib, python-multipart).
- Não renomeie campos/tabelas existentes sem atualizar frontend e testes.
- Mantenha respostas simples (dict) quando não houver schema de saída, como em `/finance` e `/reports/summary`.

## Recursos

- `references/patterns.md` — templates completos: modelo, registro, schema, router, `main.py`, migração `ALTER TABLE`, teste, inventário de rotas existentes.
