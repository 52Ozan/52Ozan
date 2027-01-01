# Wi-Fi Radar

Shows movement at home in a live 3D view of every room, using only the Wi-Fi
that is already there. No cameras, no extra sensors. The look follows
[RuView](https://github.com/ruvnet/RuView).

A body that moves disturbs the radio waves between the router and the devices
around it. The router already measures how strongly it hears each device, so
the program reads those numbers twice a second and works out where the
disturbance is.

## What it can and cannot do

- It shows **movement**: people, and larger pets. Someone sitting still looks
  the same as an empty home.
- It finds the **room**, with a spot inside it that is right to about a metre
  or two. The picture runs about three seconds behind.
- Position and amount of movement are measured. The figure's body and its walk
  are drawn.
- Two people moving at once often show as one figure.
- It is made for watching, not as an alarm.

It needs a router that reports the signal strength of its devices, and about
six devices that stay in one place (TV, printer, speaker, lamps, plugs).
Supported: **OpenWrt, ASUS, Keenetic, FRITZ!Box, UniFi, MikroTik, ZTE**. With
any other router it has only the computer's own signal, which is enough to
notice movement but not to tell the room.

ZTE boxes differ by model and provider. The program looks for the signal
strengths in every place known from reports of the ZXHN H3600 V9, H168A and
F6640. If yours keeps them elsewhere, it says so and lists the field names it
saw (no names or addresses), which is what is needed to add it.

## Start

Run the program for your system and follow the four setup steps: router,
rooms, devices, walk. The walk takes about a minute per room and teaches the
radar how each room changes the signals.

`-port 9000` uses another port, `-no-browser` does not open the browser,
`-data FOLDER` keeps the floor plan somewhere else.

## On the phone

Choose **Open on phone** on the computer and point the phone's camera at the
code. The phone shows the same live view while the computer is on, the program
is open and both are on the home Wi-Fi. Add the page to the home screen to open
it like an app. A phone can only watch: it cannot change anything and is never
told the router's login. **Turn off** ends every link handed out before.

If nothing opens on the phone: on Windows, allow Wi-Fi Radar when the firewall
asks; do not use the guest Wi-Fi; on a computer with several networks, give its
home address with `-phone-at 192.168.1.20`.

## Privacy

Everything stays at home. The view answers only to this computer, and to phones
that you let in with a code (over your home Wi-Fi, without encryption). The
router's password is sent only to addresses inside the home network, and it is
saved only if you tick the box (as plain text in your own settings folder).

## How well does it work?

| Checked on | Result |
|---|---|
| Pretend homes (6 rooms, 7 devices, one walker) | right room about 80 to 90% of the time, typical error 1.2 m |
| Real recordings of a walker in a basement ([npatwari/rti](https://github.com/npatwari/rti)), learned on one walk and tested on another | right part of five about 80% of the time, typical error 1.2 m |
| Real routers, Windows, Mac | **not yet tried**; the router conversations are tested against pretend routers only |

## Develop

    go test ./...     # the program and the router conversations
    npm test          # the movement engine
    npm run phone     # the same with a phone next to the computer
    npm run e2e       # pretend router, real program, real browser (needs Playwright)
    ./build.sh        # downloads for all three systems, in dist/

`ui/js/engine` holds the method, `ui/js/sim` the pretend home, `ui/js/view` the
3D scene, `ui/js/setup` the setup screens, `internal/` the local program. The
demo sends pretend signals through the same engine.
