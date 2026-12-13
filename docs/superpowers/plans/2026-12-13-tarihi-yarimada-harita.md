# Tarihi Yarımada Gezi Haritası Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Turkish, phone-friendly, pan/zoom vector map of Istanbul's Historic Peninsula with ~50 landmarks, search, walking routes, T1 tram and ferry piers, published as a claude.ai artifact.

**Architecture:** Python build scripts pull Overture Maps (OSM-derived) data for the bbox, project it to local metres, simplify, quantise and delta-encode it into `site/data/map.json`; curated landmarks and routes (routes computed on the real footway graph) go to `site/data/places.json`. `site/index.html` fetches both and draws them on a `<canvas>` with its own pan/zoom; no external tiles (artifact CSP forbids them).

**Tech Stack:** Python 3 + pyarrow + shapely (build), vanilla JS + Canvas 2D (page), Google Font Barlow, pytest, Playwright (smoke test).

**Spec:** `docs/superpowers/specs/2026-12-13-tarihi-yarimada-harita-design.md`

## Global Constraints
- BBOX lon 28.905–28.995, lat 40.990–41.045; Overture release 2026-11-18.0.
- Page loads only its own files + fonts.googleapis/gstatic; no remote images, no fetch to other hosts.
- All UI text Turkish. No opening hours or prices. No live location.
- Data unit: 0.5 m integers, origin lon 28.95 lat 41.0175, y grows southward.
- `map.json` ≤ 4 MB uncompressed target; page usable on a 360 px wide phone.

## Review Focus
- Touch: one-finger drag pans, two-finger pinch zooms, browser page itself never scrolls/zooms (`touch-action:none`).
- Search ignores Turkish diacritics and case: "suleymaniye", "SÜLEYMANİYE", "kapali carsi" all hit.
- Slow phone network: a loading line shows bytes received; nothing throws before data arrives.
- Dark theme (`data-theme=dark`) keeps land, water, roads and labels readable.
- Bottom sheet on a phone must not hide the selected pin: map recentres the pin into the visible area above the sheet.
- localStorage missing/throwing: "Gittim" toggle still works for the session.

---

### Task 1: Data fetch + map build
**Files:** Create `istanbul-harita/tools/fetch_overture.py`, `istanbul-harita/tools/build_map.py`, `istanbul-harita/tools/test_build.py`
**Interfaces — Produces:** `project(lon, lat) -> (int, int)`; `delta(coords: list[tuple]) -> list[int]` (flat `[x0,y0,dx1,dy1,…]`); `undelta(list[int]) -> list[tuple]`; `site/data/map.json` = `{origin, unit, bounds, names:[str], land:[[ring…]…], water, park, green, plaza, build:[ring], wall:[line], rail:[{c,p}], road:[{c,n,p}]}` where `c` = class string, `n` = index into `names` or -1.
- [ ] Test: `undelta(delta(pts)) == pts`; `project(28.95, 41.0175) == (0, 0)`; `project(28.9802, 41.0086)` (Ayasofya) has x≈2520 m*2±40, y≈990 m*2±40.
- [ ] Run pytest → fails. Implement. Run → passes.
- [ ] Run build on fetched data; check file size and that every layer is non-empty.
- [ ] Commit.

### Task 2: Places, stops, routes
**Files:** Create `istanbul-harita/tools/places.py` (curated data), `istanbul-harita/tools/build_places.py`; extend `test_build.py`
**Interfaces — Consumes:** `project`, raw `segment.parquet`. **Produces:** `walk_graph(segments) -> Graph`, `route(g, pts:[(x,y)]) -> (path:[(x,y)], metres:float)`; `site/data/places.json` = `{cats:{key:{ad,renk}}, poi:[{id,ad,cat,x,y,donem,metin,ara}], tram:[{ad,x,y}], pier:[{ad,x,y}], areas:[{ad,x,y,size}], routes:[{id,ad,ozet,stops:[poi id],p:[…delta],m:int,dk:int}]}`.
- [ ] Test: route Sultanahmet Camii → Ayasofya is 250–700 m; every route stop id exists in `poi`; every poi lies inside bounds.
- [ ] Verify landmark coordinates against Overture places/buildings by name; fix any > 60 m off.
- [ ] Implement, run tests, commit.

### Task 3: Map page
**Files:** Create `istanbul-harita/site/index.html`
**Interfaces — Consumes:** `map.json`, `places.json` as above.
- Canvas renderer: layers by zoom (buildings & street names only when zoomed in), per-theme palette from CSS vars, pins coloured by category, labels with collision skip.
- Controls: drag/wheel/pinch/double-tap, +/− buttons, "Tümü" fit button, scale bar; search (diacritic-free match on poi, streets, stops); category chips; routes list (draw route, numbered stops, km + dk); info card (bottom sheet ≤ 720 px, side panel above) with "Gittim" toggle in localStorage.
- [ ] Commit.

### Task 4: Smoke test + publish
**Files:** Create `istanbul-harita/tests/smoke.mjs`
- [ ] Playwright at 390×844 touch and 1280×800: no console errors; canvas has non-background pixels; search "suleymaniye" → first result "Süleymaniye Camii"; tapping it opens card; selecting a route shows "km"; drag changes view; dark theme screenshot reviewed.
- [ ] Publish with `publish_files` (index.html + data/*.json), commit and push branch `claude/funny-cori-bcfvi5`.
