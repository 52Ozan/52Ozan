package app

import (
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"testing/fstest"
	"time"

	"github.com/52Ozan/52Ozan/wifi-radar/internal/router"
)

func phoneLink(t *testing.T, a *App) PhoneStatus {
	t.Helper()
	for range 100 {
		a.mu.Lock()
		p := a.st.Phone
		a.mu.Unlock()
		if p.Link != "" {
			return p
		}
		time.Sleep(20 * time.Millisecond)
	}
	t.Fatal("the door did not open")
	return PhoneStatus{}
}

func TestPhoneDoor(t *testing.T) {
	store, _ := OpenStore(t.TempDir())
	a := New(store)
	ctx, stop := context.WithCancel(context.Background())
	defer stop()
	ui := fstest.MapFS{"index.html": {Data: []byte(`<meta name="radar-key" content="">`)}}
	go (&Phone{App: a, UI: ui, Port: 18760, At: "127.0.0.1"}).Run(ctx)
	a.update(func(s *Status) {
		s.Router = RouterStatus{State: "ok", User: "admin", Address: "192.168.1.1", Found: &router.Found{User: "admin"}}
		s.Stations = []router.Station{{ID: "aa:bb:cc:dd:ee:01", Name: "TV"}}
	})
	if err := a.OpenPhone(true); err != nil {
		t.Fatal(err)
	}
	p := phoneLink(t, a)
	base, key, _ := strings.Cut(p.Link, "/?k=")
	if len(key) != 32 || p.Code == "" || p.Size < 21 {
		t.Fatalf("link %q, code of %d", p.Link, p.Size)
	}
	ask := func(method, path, key string) (*http.Response, string) {
		r, _ := http.NewRequest(method, base+path, strings.NewReader(`{"rooms":[]}`))
		r.Header.Set("X-Radar-Key", key)
		res, err := http.DefaultClient.Do(r)
		if err != nil {
			return nil, err.Error()
		}
		defer res.Body.Close()
		if path == "/api/stream" && res.StatusCode == 200 {
			var line json.RawMessage
			_ = json.NewDecoder(res.Body).Decode(&line)
			return res, string(line)
		}
		b, _ := io.ReadAll(res.Body)
		return res, string(b)
	}
	if _, page := ask("GET", "/", ""); strings.Contains(page, key) || !strings.Contains(page, `content="phone"`) {
		t.Errorf("the page gives the key away: %s", page)
	}
	if r, _ := ask("GET", "/api/home", "wrong"); r.StatusCode != 403 {
		t.Error("a wrong key was let in")
	}
	if r, _ := ask("GET", "/api/home", key); r.StatusCode != 200 {
		t.Error("the right key was refused")
	}
	for _, x := range [][2]string{{"PUT", "/api/home"}, {"POST", "/api/router"}, {"DELETE", "/api/router"}, {"POST", "/api/phone"}, {"DELETE", "/api/phone"}} {
		if r, _ := ask(x[0], x[1], key); r.StatusCode < 400 {
			t.Errorf("a phone may %s %s", x[0], x[1])
		}
	}
	if _, line := ask("GET", "/api/stream", key); !strings.Contains(line, `"state":"ok"`) || strings.Contains(line, "admin") || strings.Contains(line, "192.168") || strings.Contains(line, "aa:bb") || strings.Contains(line, key) {
		t.Errorf("a phone is told %s", line)
	}
	w := httptest.NewRecorder()
	r := httptest.NewRequest("GET", "/", nil)
	r.Host = "evil.example"
	(&Phone{App: a, UI: ui}).handler(ctx, "192.168.1.5:8747", key).ServeHTTP(w, r)
	if w.Code != 403 {
		t.Error("another name was answered")
	}

	// The link outlives a restart, and ends when the door is closed.
	if again, _ := OpenStore(store.dir); again.Phone().Key != key {
		t.Error("the key was not kept")
	}
	if err := a.OpenPhone(false); err != nil {
		t.Fatal(err)
	}
	for i := 0; ; i++ {
		if r, _ := ask("GET", "/", ""); r == nil {
			break
		} else if i > 50 {
			t.Fatal("the door is still open")
		}
		time.Sleep(20 * time.Millisecond)
	}
	if store.Phone().Key != "" {
		t.Error("the old key is still valid")
	}
}
