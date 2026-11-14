#!/usr/bin/env bash
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then exec python3 iniciar.py; fi
echo "Python 3 não encontrado. Instale o Python 3.12 (https://www.python.org/downloads/)."
