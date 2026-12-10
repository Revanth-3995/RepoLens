---
id: redis-patterns
title: "In-Memory vs Distributed Caches"
status: draft-needs-review
reviewed_by: []
prerequisites: ['caching-basics']
related: ['cache-invalidation']
tags: ['system-design']
detectors: ['caching']
---

# In-Memory vs Distributed Caches

## Core Idea
In-Memory vs Distributed Caches addresses a recurring engineering trade-off around system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem In-Memory vs Distributed Caches solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
