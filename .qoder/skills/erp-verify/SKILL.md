---
name: erp-verify
description: Validate changes to the ERP Loja and diagnose failures: run backend pytest with isolated SQLite, TypeScript type-check/build, start the app locally, and fix common issues (ports, host allowlist/CORS, tokens, path errors). Use after any code change, before finishing a task, or when tests/servers fail. Triggers (EN/PT): run tests, typecheck, build, verify, start server, port in use, test failed, CORS, 401/422/409; "rodar testes", "verificar", "typecheck", "build", "erro ao iniciar", "porta ocupada", "teste falhou".
---

# Verificação do ERP Loja

## Comando único (preferido)

```bash
bash .qoder/skills/erp-verify/scripts/check.sh
```

Saída curta e LLM-friendly: `BACKEND: N passed`, `FRONTEND: typecheck OK`, `RESULTADO: OK|FALHOU` (exit code 1 em falha, com as últimas linhas do erro).

## Comandos manuais (se necessário)

```bash
cd backend && .venv/Scripts/python.exe -m pytest -q        # Windows/Git Bash
cd frontend && npx tsc -b --force
cd frontend && npm run build                               # opcional (tsc + vite build)
```

Esperado hoje: todos os testes passam (74; o número pode crescer). Nunca "conserte" um teste enfraquecendo a asserção — corrija a causa.

## Isolamento (regra de ouro)

- `backend/tests/conftest.py` cria diretório temporário e define `ERP_DATABASE_URL` **antes** de importar o app. Testes nunca tocam `backend/data/erp.db`.
- Para E2E manual, use banco temporário e portas alternativas (8001/5181) para não conflitar com a instância real:

```bash
mkdir -p .tmp-e2e
# terminal 1 (Git Bash, na raiz do projeto)
cd backend && DBWIN=$(cygpath -w "$(pwd)/../.tmp-e2e/e2e.db" | tr '\\' '/') && ERP_DATABASE_URL="sqlite:///$DBWIN" ./.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
# terminal 2
cd frontend && VITE_API_PROXY=http://127.0.0.1:8001 npm run dev -- --port 5181
```

No Linux/macOS use `$(pwd)` sem `cygpath`. Ao terminar, pare os processos e apague `.tmp-e2e`.

## Diagnóstico rápido

| Sintoma | Causa provável | Ação |
|---|---|---|
| Tela chama API e recebe 404/timeout | backend antigo ocupando a porta 8000 (ex.: cópia `erp-loja-inicial`) | feche as janelas antigas e rode `iniciar.bat` |
| Frontend abriu em 5174 | porta 5173 ocupada; `strictPort` está ativo | libere a 5173; **não** use fallback (quebra proxy/DNS) |
| `403 Blocked request. This host is not allowed.` | host fora de `allowedHosts` | use `localhost`, IP da LAN ou domínio `*.local.com`/`*.local`; ajuste a lista em `vite.config.ts` se necessário |
| 401 | token ausente/expirado | faça login de novo (`POST /api/auth/login`) |
| 422 | validação Pydantic | confira tipos e restrições (`ge`, `min_length`) no schema |
| 409 | `unique` violado (SKU, documento, e-mail) | trate o caso no fluxo; não ignore |
| `unable to open database file` | caminho POSIX em `ERP_DATABASE_URL` no Git Bash | converta com `cygpath -w` |
| pytest falha em massa | banco real apontado ou import precoce do app | respeite o `conftest.py` |
| Dados "somem" após venda/teste | está olhando outro banco (instância antiga) | verifique qual processo atende a porta e qual DB usa |

## Regras

- Nunca encerre processos que você não iniciou (podem ser instâncias do usuário).
- Nunca modifique `backend/data/erp.db` (dados reais). Testes/E2E sempre em banco temporário.
- Antes de finalizar qualquer tarefa: script verde + resumo do que mudou e como verificar.
