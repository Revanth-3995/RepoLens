---
id: jwt-vs-sessions
title: "Stateless JWTs vs Stateful Sessions"
status: draft-needs-review
reviewed_by: []
prerequisites: []
related: ['oauth2-oidc', 'password-hashing']
tags: ['security', 'auth']
detectors: ['auth']
---

# Stateless JWTs vs Stateful Sessions

## Core Idea
Stateless JWTs vs Stateful Sessions addresses a recurring engineering trade-off around security, auth. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling security, auth.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Stateless JWTs vs Stateful Sessions solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
