---
id: read-replicas
title: "Read Replicas & Replication Lag"
status: draft-needs-review
reviewed_by: []
prerequisites: ['database-indexing']
related: ['sharding']
tags: ['database', 'system-design']
detectors: ['persistence']
---

# Read Replicas & Replication Lag

## Core Idea
Read Replicas & Replication Lag addresses a recurring engineering trade-off around database, system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling database, system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Read Replicas & Replication Lag solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
