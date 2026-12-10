---
id: mocking-boundaries
title: "Test Doubles, Fakes & Mocking at Boundaries"
status: draft-needs-review
reviewed_by: []
prerequisites: ['testing-pyramid']
related: ['dependency-injection']
tags: ['testing']
detectors: []
---

# Test Doubles, Fakes & Mocking at Boundaries

## Core Idea
Test Doubles, Fakes & Mocking at Boundaries addresses a recurring engineering trade-off around testing. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling testing.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Test Doubles, Fakes & Mocking at Boundaries solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
