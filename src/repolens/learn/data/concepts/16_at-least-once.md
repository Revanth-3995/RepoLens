---
id: at-least-once
title: "Delivery Guarantees (At-Most vs At-Least vs Exactly-Once)"
status: draft-needs-review
reviewed_by: []
prerequisites: ['message-queues']
related: ['idempotency']
tags: ['distributed', 'system-design']
detectors: ['queues']
---

# Delivery Guarantees (At-Most vs At-Least vs Exactly-Once)

## Core Idea
Delivery Guarantees (At-Most vs At-Least vs Exactly-Once) addresses a recurring engineering trade-off around distributed, system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling distributed, system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Delivery Guarantees (At-Most vs At-Least vs Exactly-Once) solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
