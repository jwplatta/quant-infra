#!/usr/bin/env bash
set -euo pipefail
set -a
source /envs/secrets.env
source /envs/tickrake.env
source /envs/prod.env
source /envs/publish-day.env
set +a
exec python3 /publish-lakehouse/scheduler.py
