#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/backend"
python3 -m pip install -r requirements.txt
python3 init_db.py
python3 app.py
