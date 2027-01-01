---
id: clean-architecture
title: "Hexagonal / Clean Architecture"
status: draft-needs-review
reviewed_by: []
prerequisites: ['layered-architecture']
related: ['dependency-injection']
tags: ['architecture']
detectors: []
---

# Hexagonal / Clean Architecture

## Core Idea
Hexagonal / Clean Architecture addresses a recurring engineering trade-off around architecture. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling architecture.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Hexagonal / Clean Architecture solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
