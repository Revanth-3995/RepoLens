---
id: blocking-in-async
title: "Why Blocking I/O Stalls an Event Loop"
status: draft-needs-review
reviewed_by: []
prerequisites: ['async-event-loop']
related: ['async-event-loop']
tags: ['concurrency', 'performance']
detectors: ['blocking_in_async']
---

# Why Blocking I/O Stalls an Event Loop

## Core Idea
Why Blocking I/O Stalls an Event Loop addresses a recurring engineering trade-off around concurrency, performance. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling concurrency, performance.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Why Blocking I/O Stalls an Event Loop solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
