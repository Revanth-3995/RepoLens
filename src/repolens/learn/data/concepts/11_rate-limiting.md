---
id: rate-limiting
title: "Rate Limiting (Token Bucket & Sliding Window)"
status: draft-needs-review
reviewed_by: []
prerequisites: []
related: ['backpressure']
tags: ['api', 'system-design']
detectors: ['rate_limiting']
---

# Rate Limiting (Token Bucket & Sliding Window)

## Core Idea
Rate Limiting (Token Bucket & Sliding Window) addresses a recurring engineering trade-off around api, system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling api, system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Rate Limiting (Token Bucket & Sliding Window) solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
