# Wi-Fi Radar: design

Approved in conversation on 2027-01-01 ("Make the app").

## Intent

Show people and other moving things in a live 3D view of every room at home,
using only the Wi-Fi that is already there. It should look like the RuView
Observatory. It is for watching the home come alive, not an alarm to rely on.

## Goals

- A 3D view of all rooms, on one or more floors, with a figure for each
  separate movement and a ring that shows how uncertain the spot is.
- Live data from ordinary equipment: the signal between the router and this
  computer, and between the router and every device the router reports.
- One-time setup: draw rooms, place router and devices, walk through each room.
- Runs on Windows, macOS and Linux with nothing to install.

## Non-goals

- Body pose, breathing, heart rate, identity, fall alarms. Ordinary routers do
  not expose the data for them.
- Sensor boards, cameras, or reading other people's traffic.

## Anti-goals

- Inventing anything in live mode. Position and amount of movement are
  measured; the body and its walk are drawn and the app says so. Demo data is
  always labelled DEMO.
- Sending anything out of the home, or committing home details to this public
  repository.

## Constraints

- Browsers cannot read Wi-Fi signal strength, so a local program is required.
- Movement is seen only where it disturbs a path between the router and a
  device. One path cannot tell rooms apart; about six can.
- Readings are whole decibels, arriving from ten times a second (own computer)
  down to once every few seconds (some routers).

## Approaches

| Approach | Trade-off | |
|---|---|---|
| Local program + browser view, signal strength from the router's own device list | Works with what people own; room-level accuracy; needs a router that reports it | **chosen** |
| Capture beamforming feedback frames in monitor mode | Finer detail, but only on some laptops, fragile on current Macs, takes the computer off Wi-Fi | rejected |
| RuView itself | Needs sensor boards, which are ruled out | rejected |

## How it works

1. **Reader (Go, one file per system).** Reads this computer's signal, asks the
   router for the signal of each connected device, and sends small pings to
   placed devices so that they keep talking. Serves the view on
   `127.0.0.1` only. Phone access is off until switched on, and needs a key.
2. **Engine (JavaScript, no page access).** For every path it compares recent
   variation with the path's own quiet level. A grid over the floor plan holds
   the chance of movement at each spot. Expected disturbance per spot comes
   from geometry and walls, corrected by the walk-through of each room. The
   grid is filtered over time at walking speed, through doors. A second figure
   appears only when one mover cannot explain the readings.
3. **Walk-through.** Hold still, then walk about a minute in each room. The app
   then tests itself on held-back parts of the walk and reports how often it
   picks the right room.
4. **View (three.js).** RuView's look: dark space, blue shells from the router,
   green floor cells, glowing figure, side panels, key hints.
5. **Demo.** A simulated home goes through the same engine, so the demo shows
   the real method, including its mistakes.

## Calls made while building

- Router makers supported first: OpenWrt, ASUS, Keenetic, FRITZ!Box, UniFi,
  MikroTik, ZTE provider boxes, TP-Link (models with a dBm value). Another
  computer at home can join as an extra path when the router reports nothing.
- Home plan, learned signals and settings live in the user's config folder.
  The router password is kept in memory unless "remember" is ticked.
- English interface.

## Left to the builder

Filter constants, grid size, visual details within the RuView look.
