---
id: testing-pyramid
title: "Testing Pyramid (Unit, Integration, E2E)"
status: draft-needs-review
reviewed_by: []
prerequisites: []
related: ['mocking-boundaries']
tags: ['testing']
detectors: ['test_no_assertions']
---

# Testing Pyramid (Unit, Integration, E2E)

## Core Idea
Testing Pyramid (Unit, Integration, E2E) addresses a recurring engineering trade-off around testing. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling testing.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Testing Pyramid (Unit, Integration, E2E) solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
