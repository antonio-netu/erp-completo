#!/usr/bin/env bash
# Roda testes do backend e typecheck do frontend com saida curta.
# Uso: bash .qoder/skills/erp-verify/scripts/check.sh
set -u

ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
LOG_DIR="$(mktemp -d)"
PY="$BACKEND/.venv/Scripts/python.exe"
[ -x "$PY" ] || PY="python"
fail=0

echo "[check] backend: pytest"
if (cd "$BACKEND" && "$PY" -m pytest -q >"$LOG_DIR/pytest.log" 2>&1); then
  summary="$(grep -oE '[0-9]+ passed' "$LOG_DIR/pytest.log" | tail -1)"
  echo "BACKEND: ${summary:-pytest OK}"
else
  echo "BACKEND: FAIL"
  grep -E '^(FAILED|ERROR)' "$LOG_DIR/pytest.log" | head -10
  tail -n 4 "$LOG_DIR/pytest.log"
  fail=1
fi

echo "[check] frontend: typecheck"
if (cd "$FRONTEND" && npx tsc -b >"$LOG_DIR/tsc.log" 2>&1); then
  echo "FRONTEND: typecheck OK"
else
  echo "FRONTEND: FAIL"
  head -n 20 "$LOG_DIR/tsc.log"
  fail=1
fi

rm -rf "$LOG_DIR"
if [ "$fail" -eq 0 ]; then
  echo "RESULTADO: OK"
else
  echo "RESULTADO: FALHOU"
fi
exit "$fail"
