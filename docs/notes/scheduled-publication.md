---
date: 2026-11-28
description: Operate the weekday lakehouse publication scheduler and recover failed runs.
tags: [publication, operations]
---

# Scheduled publication

The scheduler is part of the production profile: `make prod-build` builds its
publisher image, `make prod-up` starts it, and `make prod-down` stops it. The
image can also be built separately with `make publish-script-image`. To start
only the scheduler after ensuring `tmp/logs` exists and production dependencies
are up:

```sh
mkdir -p tmp/logs
ENV=prod docker compose --project-directory . --env-file envs/secrets.env -f services/publish-lakehouse/compose.yml -f services/postgres/compose.yml -f services/tickrake/compose.yml -f services/monitoring/compose.yml -f services/minio/compose.yml -f deploy/prod.yml --profile publication up -d --no-deps publication_scheduler
```

The scheduler runs options and then order book at 16:00 America/Chicago on
weekdays, including holidays. It does not catch up missed runs. It marks the
schedule date before execution, so interruption requires manual recovery. Check
`docker logs quant-infra-prod-publication_scheduler-1`, the dataset logs, and
`tmp/logs/publication-state.jsonl`. Monthly state logs retain at least three
months; detailed logs are not rotated. Back up and migrate `tmp/logs` with the
publication ledger when moving hosts.

Every attempt creates a marker in `tmp/logs/publication-recovery/` before work
starts. Failure, abrupt termination, or a logging failure leaves the marker.
Before clearing it, confirm no publisher is running and reconcile logs, remote
staging, the SQLite ledger, Iceberg snapshots and cache. A ledger entry alone
is not proof of Iceberg membership or complete cache contents. Do not delete
or replay data until the recovery path is understood. Clear an investigated
marker with `make publish-recovery-clear DATASET=options DATE=YYYY-MM-DD`
(`DATASET` may also be `order_book` or `level_one`); then use the usual manual
Make target for that date if appropriate. Clearance does not repair data.
