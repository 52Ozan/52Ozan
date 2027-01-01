# Wi-Fi Radar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** A local program that shows movement at home in a RuView-style 3D view, from ordinary Wi-Fi signal strength.

**Architecture:** A Go program collects `{t, id, rssi}` readings and serves an embedded web page. All sensing maths is DOM-free JavaScript shared by live mode, the demo and the tests. The view only draws what the engine returns.

**Tech Stack:** Go 1.27 (x/sys, x/net, mdlayher/wifi), plain ES modules, three.js 0.188 (vendored), `node --test`, Playwright for end-to-end checks.

**Spec:** `docs/superpowers/specs/2027-01-01-wifi-radar-design.md`

## Global Constraints

- No network requests outside the home; no external fonts or scripts.
- Live mode never shows generated data; demo mode always shows the word DEMO.
- No home plan, device address, or password in the repository or in logs.
- Server binds `127.0.0.1` unless phone access is on; every API call needs the session key and an expected Host header.
- Everything in `wifi-radar/`.

## Review Focus

1. Router stops answering or reboots mid-session: the view says so and recovers; old readings never look live. (Task 3)
2. Router repeats a cached value for many seconds: must not read as "no movement with certainty". (Task 2)
3. Wrong router password: clear message, no lock-out through repeated tries. (Task 3)
4. Rooms moved or a device re-placed after the walk-through: learned data for it is marked outdated, not silently used. (Task 5)
5. Computer on a cable, with no Wi-Fi of its own: still works from the router's list. (Task 3, 6)

## Interfaces

- Reading: `{t: number /* ms */, id: string /* "self" or device MAC, lower case */, rssi: number /* dBm */}`
- Home: `{version:1, rooms:[{id,name,floor,x,y,w,d}], doors:[{id,x,y,floor,axis}], router:{x,y,z,floor}, devices:[{id,name,kind,x,y,z,floor}], learned:{still, rooms}}` (metres)
- `class Radar { constructor(home, opts); push(readings); step(t) -> Frame }`
- Frame: `{t, state:'learning'|'quiet'|'moving'|'nodata', level, tracks:[{id,x,y,floor,room,certainty,radius,level,since,lastSeen,active}], cells:Float32Array, rooms:{[id]:p}, paths:[{id,rssi,variation,activity,fresh}]}`

## Tasks

1. **Plan geometry** `ui/js/engine/plan.js`: grid cells, walls, doors, reachability. Tests: cells stay inside rooms, doors connect rooms, wall count between two points.
2. **Engine** `links.js`, `model.js`, `radar.js`, `learn.js` and the simulator `ui/js/sim/`. Tests on a simulated home: quiet home stays quiet; mover is found in the right room well above chance; second mover appears only when present; stale readings give `nodata`. Plus a check on the public basement recordings of `npatwari/rti` when a local copy exists.
3. **Reader program** `main.go`, `internal/`. Tests with pretend routers: each maker's login, list, wrong password, reboot; server refuses a foreign Host or a missing key; home file is private to the user.
4. **3D view** `ui/js/view/`. Check by screenshot, desktop and phone size.
5. **Setup** `ui/js/setup/`: rooms, router and devices, walk-through with self-test, phone link.
6. **End to end**: pretend router fed by the simulator, real program, real browser: set up, learn, track. Package for three systems, README, demo page.
