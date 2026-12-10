---
id: retries-backoff
title: "Retries, Exponential Backoff & Jitter"
status: draft-needs-review
reviewed_by: []
prerequisites: []
related: ['idempotency', 'circuit-breaker']
tags: ['resilience', 'system-design']
detectors: ['retries']
---

# Retries, Exponential Backoff & Jitter

## Core Idea
Retries, Exponential Backoff & Jitter addresses a recurring engineering trade-off around resilience, system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling resilience, system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Retries, Exponential Backoff & Jitter solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
