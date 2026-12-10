---
id: cors-origin
title: "Same-Origin Policy & CORS"
status: draft-needs-review
reviewed_by: []
prerequisites: ['xss-csrf']
related: []
tags: ['security', 'web']
detectors: []
---

# Same-Origin Policy & CORS

## Core Idea
Same-Origin Policy & CORS addresses a recurring engineering trade-off around security, web. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling security, web.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Same-Origin Policy & CORS solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
