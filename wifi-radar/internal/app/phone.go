package app

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"net"
	"net/http"
	"strconv"
	"strings"
	"time"

	"rsc.io/qr"

	"github.com/52Ozan/52Ozan/wifi-radar/internal/router"
)

// PhoneStatus is what the "Open on phone" window shows.
type PhoneStatus struct {
	On       bool   `json:"on"`
	Link     string `json:"link"`
	Code     string `json:"code"` // the link as a QR code: an SVG path
	Size     int    `json:"size"` // width of the code in squares
	Watching int    `json:"watching"`
	Message  string `json:"message"`
}

// PhoneSettings are kept so that a link saved on the phone goes on working.
type PhoneSettings struct {
	On  bool   `json:"on"`
	Key string `json:"key"`
}

// Phone is a second, view-only door for phones on the home Wi-Fi. It is closed
// until the person opens it. Behind it are the picture and the floor plan; the
// router login and every setting stay with this computer.
type Phone struct {
	App  *App
	UI   fs.FS
	Port int
	At   string // this computer's address at home; found by itself when empty
	wake chan struct{}
}

const phoneCheck = 5 * time.Second

// Run opens and closes the door until the context ends.
func (p *Phone) Run(ctx context.Context) {
	p.wake = p.App.phoneWake
	for ctx.Err() == nil {
		set := p.App.store.Phone()
		if !set.On {
			p.App.setPhone(PhoneStatus{})
			select {
			case <-ctx.Done():
			case <-p.wake:
			}
			continue
		}
		at := p.address()
		if at == "" {
			p.App.setPhone(PhoneStatus{On: true, Message: "This computer is not connected to a home network."})
			p.pause(ctx, phoneCheck)
			continue
		}
		ln, err := p.listen(at)
		if err != nil {
			p.App.setPhone(PhoneStatus{On: true, Message: "The link for phones could not be opened: " + err.Error() + "."})
			p.pause(ctx, phoneCheck)
			continue
		}
		p.serve(ctx, ln, at, set)
	}
}

// serve answers phones until the door is closed or the address changes.
func (p *Phone) serve(ctx context.Context, ln net.Listener, at string, set PhoneSettings) {
	run, stop := context.WithCancel(ctx)
	defer stop()
	host := ln.Addr().String()
	srv := &http.Server{Handler: p.handler(run, host, set.Key), ReadHeaderTimeout: 5 * time.Second}
	st := PhoneStatus{On: true, Link: "http://" + host + "/?k=" + set.Key}
	st.Code, st.Size = code(st.Link)
	p.App.setPhone(st)
	failed := make(chan struct{})
	go func() { _ = srv.Serve(ln); close(failed) }()
	for {
		woken := p.pause(run, phoneCheck)
		now := p.App.store.Phone()
		moved := !woken && p.address() != at
		select {
		case <-failed:
			moved = true
		default:
		}
		if run.Err() != nil || now != set || moved {
			stop()
			_ = srv.Close()
			return
		}
	}
}

// pause waits, and reports whether a changed setting ended it early.
func (p *Phone) pause(ctx context.Context, d time.Duration) bool {
	select {
	case <-ctx.Done():
	case <-time.After(d):
	case <-p.wake:
		return true
	}
	return false
}

func (p *Phone) listen(at string) (net.Listener, error) {
	var last error
	for port := p.Port; port < p.Port+10; port++ {
		ln, err := net.Listen("tcp", net.JoinHostPort(at, strconv.Itoa(port)))
		if err == nil {
			return ln, nil
		}
		last = err
	}
	var op *net.OpError
	if errors.As(last, &op) {
		last = op.Err
	}
	return nil, last
}

// address is this computer's address on the home network, or "".
func (p *Phone) address() string {
	if p.At != "" {
		return p.At
	}
	if gw := gateway(); gw != "" {
		// Choosing the way to the router sends nothing.
		if c, err := net.Dial("udp4", net.JoinHostPort(gw, "9")); err == nil {
			defer c.Close()
			if a, ok := c.LocalAddr().(*net.UDPAddr); ok && a.IP.IsPrivate() {
				return a.IP.String()
			}
		}
	}
	return ""
}

// handler is the door itself: files, the floor plan and the picture, all read-only.
func (p *Phone) handler(ctx context.Context, host, key string) http.Handler {
	s := &Server{App: p.App, UI: p.UI, key: key, ctx: ctx, phone: true}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /{$}", s.index)
	mux.Handle("GET /", http.FileServerFS(p.UI))
	mux.HandleFunc("GET /api/home", s.guard(s.home))
	mux.HandleFunc("GET /api/stream", s.guard(func(w http.ResponseWriter, r *http.Request) {
		p.App.watch(1)
		defer p.App.watch(-1)
		s.stream(w, r)
	}))
	return shield(mux, "Scan the code on the computer again.", host)
}

// forPhone leaves out everything that only the setup screens need.
func (s Status) forPhone() Status {
	return Status{
		Self:   SelfStatus{OK: s.Self.OK, RSSI: s.Self.RSSI},
		Router: RouterStatus{State: s.Router.State, Message: s.Router.Message},
		HomeNo: s.HomeNo, Stations: []router.Station{},
	}
}

func (a *App) setPhone(p PhoneStatus) {
	a.update(func(s *Status) { p.Watching = s.Phone.Watching; s.Phone = p })
}

func (a *App) watch(n int) { a.update(func(s *Status) { s.Phone.Watching += n }) }

// OpenPhone opens the door for phones, or closes it. Closing throws the key
// away, so links and codes handed out before stop working.
func (a *App) OpenPhone(on bool) error {
	set := a.store.Phone()
	if set.On == on {
		return nil
	}
	set = PhoneSettings{On: on}
	if on {
		raw := make([]byte, 16)
		_, _ = rand.Read(raw)
		set.Key = hex.EncodeToString(raw)
	}
	if err := a.store.SavePhone(set); err != nil {
		return err
	}
	select {
	case a.phoneWake <- struct{}{}:
	default:
	}
	return nil
}

func (s *Server) openPhone(on bool) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		if err := s.App.OpenPhone(on); err != nil {
			send(w, 500, map[string]string{"error": "That could not be saved: " + err.Error()})
			return
		}
		send(w, 200, map[string]bool{"ok": true})
	}
}

// code draws a link as a QR code.
func code(link string) (path string, size int) {
	c, err := qr.Encode(link, qr.M)
	if err != nil {
		return "", 0
	}
	var b strings.Builder
	for y := range c.Size {
		for x := 0; x < c.Size; x++ {
			n := 0
			for c.Black(x+n, y) {
				n++
			}
			if n > 0 {
				fmt.Fprintf(&b, "M%d %dh%dv1h-%dz", x, y, n, n)
				x += n
			}
		}
	}
	return b.String(), c.Size
}

// Phone returns whether phones may watch, and their key.
func (s *Store) Phone() PhoneSettings { s.mu.Lock(); defer s.mu.Unlock(); return s.phone }

// SavePhone stores that.
func (s *Store) SavePhone(p PhoneSettings) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	b, _ := json.Marshal(p)
	if err := s.write("phone.json", b); err != nil {
		return err
	}
	s.phone = p
	return nil
}
