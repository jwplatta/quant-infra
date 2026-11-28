---
date: 2026-11-28
description: Schedule and safeguard daily options and order-book publication.
tags: [publication, operations]
---

# Scheduled publication

Separate dataset flows, retain manual entry points, and run options and order book
at 16:00 Chicago weekdays in a dedicated Compose service. Serialize all attempts,
record durable handoff state, and require investigation before retrying interrupted
or failed dates. Validate with isolated stubs before any production deployment.
