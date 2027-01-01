---
id: websockets-sse
title: "Polling vs SSE vs WebSockets"
status: draft-needs-review
reviewed_by: []
prerequisites: []
related: ['backpressure']
tags: ['web', 'system-design']
detectors: []
---

# Polling vs SSE vs WebSockets

## Core Idea
Polling vs SSE vs WebSockets addresses a recurring engineering trade-off around web, system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling web, system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Polling vs SSE vs WebSockets solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
