---
id: sharding
title: "Horizontal Sharding & Partition Keys"
status: draft-needs-review
reviewed_by: []
prerequisites: ['read-replicas']
related: ['consistent-hashing']
tags: ['database', 'system-design']
detectors: []
---

# Horizontal Sharding & Partition Keys

## Core Idea
Horizontal Sharding & Partition Keys addresses a recurring engineering trade-off around database, system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling database, system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Horizontal Sharding & Partition Keys solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
