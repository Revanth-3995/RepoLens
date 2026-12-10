---
id: password-hashing
title: "Password Hashing (Argon2 / bcrypt / Salt)"
status: draft-needs-review
reviewed_by: []
prerequisites: ['jwt-vs-sessions']
related: ['secrets-management']
tags: ['security']
detectors: ['auth']
---

# Password Hashing (Argon2 / bcrypt / Salt)

## Core Idea
Password Hashing (Argon2 / bcrypt / Salt) addresses a recurring engineering trade-off around security. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling security.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Password Hashing (Argon2 / bcrypt / Salt) solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
