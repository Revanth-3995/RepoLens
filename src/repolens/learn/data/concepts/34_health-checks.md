---
id: health-checks
title: "Liveness vs Readiness Probes"
status: draft-needs-review
reviewed_by: []
prerequisites: ['graceful-shutdown']
related: ['structured-logging']
tags: ['operations']
detectors: []
---

# Liveness vs Readiness Probes

## Core Idea
Liveness vs Readiness Probes addresses a recurring engineering trade-off around operations. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling operations.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Liveness vs Readiness Probes solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
