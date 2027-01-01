---
id: backpressure
title: "Backpressure & Load Shedding"
status: draft-needs-review
reviewed_by: []
prerequisites: ['rate-limiting']
related: ['circuit-breaker']
tags: ['resilience', 'system-design']
detectors: []
---

# Backpressure & Load Shedding

## Core Idea
Backpressure & Load Shedding addresses a recurring engineering trade-off around resilience, system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling resilience, system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Backpressure & Load Shedding solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
