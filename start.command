#!/usr/bin/env bash
# donga? – start the app (macOS / Linux). Double-click in Finder, or run ./start.command
cd "$(dirname "$0")" || exit 1

PY="${PYTHON:-python3}"
if ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
  echo "Fant ikke Python 3.10 eller nyere."
  echo "Installer fra https://www.python.org/downloads/ og prøv igjen."
  read -r -p "Trykk Enter for å lukke…" _
  exit 1
fi

if [ ! -x .venv/bin/python ]; then
  echo "Første gang: installerer donga? (tar 1–3 minutter)…"
  "$PY" -m venv .venv || exit 1
  .venv/bin/python -m pip install -q --upgrade pip
fi
.venv/bin/python -m pip install -q -r requirements.txt --only-binary=:all: \
  || .venv/bin/python -m pip install -q -r requirements.txt || exit 1

echo "Starter donga? – åpner http://localhost:8501 i nettleseren. Lukk dette vinduet for å stoppe."
exec .venv/bin/python -m streamlit run app.py "$@"
