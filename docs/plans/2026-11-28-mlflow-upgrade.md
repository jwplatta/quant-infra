---
date: 2026-11-28
description: Restore the MLflow service and upgrade its SQL backend to version 3.18.0.
tags: [mlflow, operations]
---

# MLflow upgrade

Build the 3.18.0 image while the current service runs. Stop only MLflow, migrate only the MLflow PostgreSQL database using the new image, and recreate
only MLflow with its existing artifact volume. Verify version, health, and
tracking API. Keep PostgreSQL and other services running. The user declined a database backup; an image rollback alone cannot undo the schema migration.
