---
id: xss-csrf
title: "XSS & CSRF Defenses (CSP, SameSite, Tokens)"
status: draft-needs-review
reviewed_by: []
prerequisites: ['input-validation']
related: ['cors-origin']
tags: ['security', 'web']
detectors: []
---

# XSS & CSRF Defenses (CSP, SameSite, Tokens)

## Core Idea
XSS & CSRF Defenses (CSP, SameSite, Tokens) addresses a recurring engineering trade-off around security, web. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling security, web.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem XSS & CSRF Defenses (CSP, SameSite, Tokens) solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
