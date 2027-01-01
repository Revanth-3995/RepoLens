---
id: slo-sli
title: "SLIs, SLOs & Error Budgets"
status: draft-needs-review
reviewed_by: []
prerequisites: ['metrics-vs-traces']
related: []
tags: ['observability', 'system-design']
detectors: []
---

# SLIs, SLOs & Error Budgets

## Core Idea
SLIs, SLOs & Error Budgets addresses a recurring engineering trade-off around observability, system-design. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling observability, system-design.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem SLIs, SLOs & Error Budgets solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
