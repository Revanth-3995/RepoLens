---
id: composite-indexes
title: "Composite Indexes & Leftmost Prefix Rule"
status: draft-needs-review
reviewed_by: []
prerequisites: ['database-indexing']
related: ['pagination']
tags: ['database']
detectors: ['persistence']
---

# Composite Indexes & Leftmost Prefix Rule

## Core Idea
Composite Indexes & Leftmost Prefix Rule addresses a recurring engineering trade-off around database. Understanding when it applies—and when simpler alternatives suffice—is a frequent interview topic.

## When It Matters in Code
- Look for explicit boundaries in modules handling database.
- Verify failure modes, resource limits, and testability around these paths.

## Interview Talking Points
- Explain the concrete problem Composite Indexes & Leftmost Prefix Rule solves in your own project.
- Discuss the trade-offs (latency, memory, operational complexity) and what breaks first at 10x scale.
