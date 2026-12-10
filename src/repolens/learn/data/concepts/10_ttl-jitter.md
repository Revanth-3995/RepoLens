---
id: ttl-jitter
title: "TTL Jitter & Thundering Herd"
status: draft-needs-review
reviewed_by: []
prerequisites: ['cache-invalidation']
related: ['rate-limiting']
tags: ['system-design']
detectors: []
---

# TTL Jitter & Thundering Herd

## Core Idea
TTL Jitter & Thundering Herd addresses a recurring engineering trade-off around system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem TTL Jitter & Thundering Herd solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
