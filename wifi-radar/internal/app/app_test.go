package app

import (
	"context"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"testing/fstest"
)

func serve(t *testing.T) (*Server, func(method, path, host, key, body string) *httptest.ResponseRecorder) {
	store, err := OpenStore(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	s := &Server{App: New(store), Port: "8737", UI: fstest.MapFS{"index.html": {Data: []byte(`<meta name="radar-key" content="">`)}}}
	h := s.Handler(context.Background())
	return s, func(method, path, host, key, body string) *httptest.ResponseRecorder {
		r := httptest.NewRequest(method, path, strings.NewReader(body))
		r.Host = host
		r.Header.Set("X-Radar-Key", key)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w
	}
}

func TestOnlyThisPageIsAnswered(t *testing.T) {
	s, call := serve(t)
	if w := call("GET", "/", "127.0.0.1:8737", "", ""); w.Code != 200 || !strings.Contains(w.Body.String(), s.key) {
		t.Fatalf("the page lacks its key: %s", w.Body)
	}
	for _, host := range []string{"evil.example", "evil.example:8737", "192.168.1.5:8737"} {
		if w := call("GET", "/", host, "", ""); w.Code != 403 || strings.Contains(w.Body.String(), s.key) {
			t.Errorf("host %s was answered", host)
		}
	}
	if w := call("GET", "/api/home", "127.0.0.1:8737", "", ""); w.Code != 403 {
		t.Error("the home was given without the key")
	}
	if w := call("GET", "/api/home", "127.0.0.1:8737", s.key, ""); w.Code != 200 {
		t.Error("the home was refused with the key")
	}
}

func TestHomeIsKept(t *testing.T) {
	s, call := serve(t)
	home := `{"version":1,"rooms":[{"id":"a"}],"devices":[{"id":"tv","x":1,"y":2},{"id":"phone"}]}`
	if w := call("PUT", "/api/home", "localhost:8737", s.key, home); w.Code != 200 {
		t.Fatal(w.Body)
	}
	if w := call("PUT", "/api/home", "localhost:8737", s.key, `{"rooms":`); w.Code != 400 {
		t.Error("a broken home was accepted")
	}
	again, err := OpenStore(s.App.store.dir)
	if err != nil || string(again.Home()) != home {
		t.Fatalf("lost the home: %v %s", err, again.Home())
	}
	if p := again.Placed(); !p["tv"] || p["phone"] {
		t.Errorf("placed: %v", p)
	}
}

func TestPasswordIsSavedOnlyWhenAsked(t *testing.T) {
	s, _ := serve(t)
	for _, remember := range []bool{false, true} {
		if err := s.App.store.SaveRouter(RouterSettings{Kind: "zte", Password: "s3cret", Remember: remember}); err != nil {
			t.Fatal(err)
		}
		b, _ := os.ReadFile(filepath.Join(s.App.store.dir, "router.json"))
		if strings.Contains(string(b), "s3cret") != remember {
			t.Errorf("remember %v, file %s", remember, b)
		}
	}
}

func TestUnreadableHomeIsNotOverwritten(t *testing.T) {
	dir := t.TempDir()
	_ = os.WriteFile(filepath.Join(dir, "home.json"), []byte("not json"), 0o600)
	s, err := OpenStore(dir)
	if err != nil || string(s.Home()) != emptyHome {
		t.Fatal(err)
	}
	if b, _ := os.ReadFile(filepath.Join(dir, "home-unreadable.json")); string(b) != "not json" {
		t.Error("the old file is gone")
	}
}
