---
id: rbac-abac
title: "RBAC vs ABAC Authorization"
status: draft-needs-review
reviewed_by: []
prerequisites: ['jwt-vs-sessions']
related: ['input-validation']
tags: ['security']
detectors: ['auth']
---

# RBAC vs ABAC Authorization

## Core Idea
RBAC vs ABAC Authorization addresses a recurring engineering trade-off around security. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling security.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem RBAC vs ABAC Authorization solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
