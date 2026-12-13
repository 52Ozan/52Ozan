# İstanbul Gezi Haritası Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** City-centre version of the Historic Peninsula map, loading detail tiles on demand.
**Architecture:** Same pipeline as the peninsula map (Overture → projected, delta-encoded JSON → canvas page). New: `overview.json` (coast, roads a–t, rail, ferries, big parks, area labels) plus `t/{i}_{j}.json` 2.5 km tiles (buildings, all roads, small areas, street labels) and a lazily loaded `streets.json` search index.
**Tech Stack:** Python + pyarrow + shapely, vanilla JS canvas, pytest, Playwright.
**Spec:** `docs/superpowers/specs/2026-12-13-istanbul-sehir-harita-design.md`

## Global Constraints
- BBOX lon 28.84–29.12, lat 40.84–41.19; origin lon 28.98 lat 41.02; unit 0.5 m; tile 5000 units.
- Publish ≤ 256 files and ≤ 64 MiB per call; overview.json target ≤ 4 MB.
- Turkish UI; no live location; no hours/prices except stable facts already used.

## Review Focus
- Panning on a phone must not trigger dozens of tile downloads at once (≤ 4 parallel, only visible tiles, LRU cache).
- Tiles still loading: map stays usable with overview roads; a small "Bölge yükleniyor" line shows.
- Same-named streets in different districts are separate search results labelled with their semt.
- Search for an ilçe or semt ("kadikoy", "kuzguncuk") flies there.
- Island and Asian-side routes compute on their own street graphs (no impossible bridges).

---
### Task 1: Fetch city data; make origin configurable in build_map (`set_origin`), test it.
### Task 2: `tools/city_build.py` → overview.json, tiles, streets.json; tests for tile assignment and street clustering.
### Task 3: `tools/city_places.py` (curated ~150 POIs, piers, routes) + `city_build_places.py` (coordinate check against named features, stations with line names from rail segment names, area labels from divisions, routes per bbox subgraph) → places.json; tests.
### Task 4: `sehir/index.html` from the peninsula page: overview + tile loader, area/semt search, lazy street search; smoke test `tests/smoke_city.cjs`; publish as a new artifact; commit.
