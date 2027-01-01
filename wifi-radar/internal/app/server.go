package app

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"io"
	"io/fs"
	"net/http"
	"slices"
	"time"

	"github.com/52Ozan/52Ozan/wifi-radar/internal/router"
)

// Server shows the view and answers it. It is reachable from this computer
// only, and only under its own name, so no other website can read it.
type Server struct {
	App   *App
	UI    fs.FS
	Port  string
	key   string
	ctx   context.Context
	phone bool // this is the view-only door for phones
}

// Handler builds the HTTP handler.
func (s *Server) Handler(ctx context.Context) http.Handler {
	raw := make([]byte, 16)
	_, _ = rand.Read(raw)
	s.key, s.ctx = hex.EncodeToString(raw), ctx
	mux := http.NewServeMux()
	files := http.FileServerFS(s.UI)
	mux.HandleFunc("GET /{$}", s.index)
	mux.Handle("GET /", files)
	mux.HandleFunc("GET /hello", func(w http.ResponseWriter, _ *http.Request) { _, _ = io.WriteString(w, "wifi-radar") })
	mux.HandleFunc("GET /api/home", s.guard(s.home))
	mux.HandleFunc("PUT /api/home", s.guard(s.saveHome))
	mux.HandleFunc("GET /api/stream", s.guard(s.stream))
	mux.HandleFunc("POST /api/router", s.guard(s.connect))
	mux.HandleFunc("DELETE /api/router", s.guard(func(w http.ResponseWriter, r *http.Request) {
		s.App.Disconnect()
		_ = s.App.store.SaveRouter(RouterSettings{})
		send(w, 200, map[string]bool{"ok": true})
	}))
	mux.HandleFunc("POST /api/phone", s.guard(s.openPhone(true)))
	mux.HandleFunc("DELETE /api/phone", s.guard(s.openPhone(false)))
	return shield(mux, "Open http://127.0.0.1:"+s.Port+" on this computer.", "127.0.0.1:"+s.Port, "localhost:"+s.Port)
}

// shield answers only under the given names and sets the headers that keep
// other websites out.
func shield(next http.Handler, otherwise string, hosts ...string) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !slices.Contains(hosts, r.Host) {
			http.Error(w, otherwise, http.StatusForbidden)
			return
		}
		h := w.Header()
		h.Set("X-Content-Type-Options", "nosniff")
		h.Set("X-Frame-Options", "DENY")
		h.Set("Referrer-Policy", "no-referrer")
		h.Set("Cache-Control", "no-cache")
		h.Set("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'")
		next.ServeHTTP(w, r)
	})
}

func (s *Server) home(w http.ResponseWriter, _ *http.Request) { send(w, 200, s.App.store.Home()) }

// index puts this run's key into the page. A phone brings its key in its link.
func (s *Server) index(w http.ResponseWriter, _ *http.Request) {
	b, err := fs.ReadFile(s.UI, "index.html")
	if err != nil {
		http.Error(w, err.Error(), 500)
		return
	}
	key := s.key
	if s.phone {
		key = "phone"
	}
	b = bytes.Replace(b, []byte(`name="radar-key" content=""`), []byte(`name="radar-key" content="`+key+`"`), 1)
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	_, _ = w.Write(b)
}

func (s *Server) guard(h http.HandlerFunc) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		if subtle.ConstantTimeCompare([]byte(r.Header.Get("X-Radar-Key")), []byte(s.key)) != 1 {
			send(w, 403, map[string]string{"error": "Reload this page."})
			return
		}
		h(w, r)
	}
}

func send(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(v)
}

func (s *Server) saveHome(w http.ResponseWriter, r *http.Request) {
	b, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 2<<20))
	if err == nil {
		err = s.App.store.SaveHome(b)
	}
	if err != nil {
		send(w, 400, map[string]string{"error": "The home could not be saved: " + err.Error()})
		return
	}
	s.App.update(func(st *Status) { st.HomeNo++ })
	send(w, 200, map[string]bool{"ok": true})
}

func (s *Server) connect(w http.ResponseWriter, r *http.Request) {
	var in RouterSettings
	if json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<16)).Decode(&in) != nil {
		send(w, 400, map[string]string{"error": "The form was incomplete."})
		return
	}
	if in.Kind == "" { // another address than the detected one
		in.Kind = router.Detect(r.Context(), in.Address).Kind
		if in.Kind == "" {
			send(w, 200, map[string]string{"error": "This router's make is not supported yet, or the address is wrong."})
			return
		}
	}
	if err := s.App.Connect(s.ctx, in); err != nil {
		send(w, 200, map[string]string{"error": plain(err)})
		return
	}
	send(w, 200, map[string]bool{"ok": true})
}

// stream sends readings and status changes as JSON lines. It starts with the
// last minute and a half, so a reloaded page has its picture back at once.
func (s *Server) stream(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/x-ndjson")
	wake := make(chan struct{}, 1)
	a := s.App
	a.mu.Lock()
	a.subs[wake] = true
	a.mu.Unlock()
	defer func() { a.mu.Lock(); delete(a.subs, wake); a.mu.Unlock() }()
	enc, flush := json.NewEncoder(w), http.NewResponseController(w)
	var last int64
	rev := -1
	for {
		a.mu.Lock()
		var rows [][3]any
		at := last
		for _, x := range a.ring {
			if x.T > last {
				rows = append(rows, [3]any{x.T, x.ID, x.RSSI})
				at = max(at, x.T)
			}
		}
		last = at
		msg := map[string]any{"now": time.Now().UnixMilli(), "r": rows}
		if a.rev != rev {
			rev = a.rev
			st := a.st
			st.Stations = append([]router.Station{}, a.st.Stations...)
			if s.phone {
				st = st.forPhone()
			}
			msg["status"] = st
		}
		a.mu.Unlock()
		if enc.Encode(msg) != nil || flush.Flush() != nil {
			return
		}
		wait(r.Context(), 200*time.Millisecond) // gathers a few readings per line
		select {
		case <-r.Context().Done():
			return
		case <-s.ctx.Done():
			return
		case <-wake:
		case <-time.After(time.Second):
		}
	}
}
