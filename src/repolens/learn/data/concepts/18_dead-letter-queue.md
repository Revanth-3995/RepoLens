---
id: dead-letter-queue
title: "Dead-Letter Queues & Poison Messages"
status: draft-needs-review
reviewed_by: []
prerequisites: ['message-queues']
related: ['retries-backoff']
tags: ['system-design']
detectors: ['queues']
---

# Dead-Letter Queues & Poison Messages

## Core Idea
Dead-Letter Queues & Poison Messages addresses a recurring engineering trade-off around system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Dead-Letter Queues & Poison Messages solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
