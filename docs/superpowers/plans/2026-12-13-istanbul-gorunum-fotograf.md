# Görünüm, Fotoğraf ve Düzeltmeler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prettier city map with photos and richer place cards; fix the known data problems.
**Architecture:** New `tools/commons_photos.py` (category → page image + licence → resized JPEGs in `sehir/img/`, metadata in `photos.json`), wider rail fetch for full lines, places/lines builders updated; page restyled (palette, 3D buildings, glyph pins, glass panels, photo card).
**Tech Stack:** Python (pyarrow, shapely, Pillow, urllib), vanilla JS canvas, pytest, Playwright.
**Spec:** `docs/superpowers/specs/2026-12-13-istanbul-gorunum-fotograf-design.md`

## Global Constraints
- Commons: one request at a time, ≥3 s apart, back off on 429; thumbnails only at 960 px.
- Images: 720 px JPEG ≤ ~110 KB + 120 px list thumbs; credit shown with every photo.
- Publish ≤ 256 files per call (split calls, patch mode).

## Review Focus
- A place without a photo still shows a clean card (no broken image).
- Photo credit (author, licence, link) visible for every photo.
- Links (Vikipedi, Apple/Google directions) open outside and carry correct coordinates.
- 3D buildings don't slow panning on a phone (only at close zoom).
- Lines outside the map area draw over the grey area without errors; station lists complete.

### Task 1: Data fixes — wide rail fetch, station kind rules, branch-aware order, coordinates, colours; tests.
### Task 2: Photos — category list, Commons fetch, resize, contact-sheet review, photos.json; tests for metadata cleanup.
### Task 3: Page restyle + photo card + links; smoke test; publish; commit.
