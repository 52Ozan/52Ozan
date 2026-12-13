# Raylı Sistem Hatları Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Draw rail lines on the city map and add a "Hatlar" tab with ordered stations.
**Architecture:** `tools/city_build_lines.py` reads segment.parquet + places.json → `sehir/data/lines.json` `{lines:[{ref, ad, tur, renk, parts:[[u, ...delta]], bb, stops:[station idx]}]}`. Page loads it with the overview and draws it instead of the old tram/train layers.
**Tech Stack:** Python + shapely, vanilla JS canvas, pytest, Playwright.
**Spec:** `docs/superpowers/specs/2026-12-13-istanbul-hatlar-design.md`

## Global Constraints
- Exclude class `unknown` (construction). Turkish UI. Origin/unit as city map.

## Review Focus
- A station on two lines appears in both line lists, in the right order.
- Selecting a line from search, list or station card highlights the same line.
- Phone: three tabs fit in 360 px.
- "Ulaşım" off hides lines and markers; a selected line still shows.
- Branch lines (M2 Seyrantepe) don't scramble the main line's station order.

### Task 1: `split_tunnels(g, row)`, `clean_name(ref, name)`, `order_stops(line, pts)` + tests; build lines.json.
### Task 2: Page: load/draw lines, Hatlar tab, line card, search, station badges; smoke test additions; republish; commit.
