package app

import (
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"sync"
)

// RouterSettings is the saved router login.
type RouterSettings struct {
	Kind     string `json:"kind"`
	Address  string `json:"address"`
	User     string `json:"user"`
	Password string `json:"password,omitempty"`
	Remember bool   `json:"remember"`
}

// Store keeps the floor plan and the settings in the person's own folder.
type Store struct {
	dir    string
	mu     sync.Mutex
	home   json.RawMessage
	router RouterSettings
	phone  PhoneSettings
	placed map[string]bool
}

const emptyHome = `{"version":1,"rooms":[],"doors":[],"router":null,"devices":[],"learned":null}`

// OpenStore reads what was saved before.
func OpenStore(dir string) (*Store, error) {
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return nil, err
	}
	s := &Store{dir: dir, home: json.RawMessage(emptyHome), placed: map[string]bool{}}
	if b, err := os.ReadFile(filepath.Join(dir, "home.json")); err == nil {
		if s.setHome(b) != nil {
			// Keep the unreadable file for the person instead of writing over it.
			_ = os.Rename(filepath.Join(dir, "home.json"), filepath.Join(dir, "home-unreadable.json"))
		}
	}
	if b, err := os.ReadFile(filepath.Join(dir, "router.json")); err == nil {
		_ = json.Unmarshal(b, &s.router)
	}
	if b, err := os.ReadFile(filepath.Join(dir, "phone.json")); err == nil {
		if json.Unmarshal(b, &s.phone) != nil || len(s.phone.Key) != 32 {
			s.phone = PhoneSettings{} // without a proper key the door stays shut
		}
	}
	return s, nil
}

func (s *Store) setHome(b []byte) error {
	var h struct {
		Rooms   []json.RawMessage `json:"rooms"`
		Devices []struct {
			ID string   `json:"id"`
			X  *float64 `json:"x"`
		} `json:"devices"`
	}
	if err := json.Unmarshal(b, &h); err != nil {
		return err
	}
	if h.Rooms == nil {
		return errors.New("the floor plan has no rooms list")
	}
	s.home, s.placed = append(json.RawMessage(nil), b...), map[string]bool{}
	for _, d := range h.Devices {
		if d.X != nil {
			s.placed[d.ID] = true
		}
	}
	return nil
}

// Home returns the saved floor plan as JSON.
func (s *Store) Home() json.RawMessage { s.mu.Lock(); defer s.mu.Unlock(); return s.home }

// SaveHome stores a floor plan.
func (s *Store) SaveHome(b []byte) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if err := s.setHome(b); err != nil {
		return err
	}
	return s.write("home.json", b)
}

// Placed lists the devices that have a place in the floor plan.
func (s *Store) Placed() map[string]bool { s.mu.Lock(); defer s.mu.Unlock(); return s.placed }

// Router returns the saved login.
func (s *Store) Router() RouterSettings { s.mu.Lock(); defer s.mu.Unlock(); return s.router }

// SaveRouter stores the login. The password goes to disk only if asked.
func (s *Store) SaveRouter(r RouterSettings) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if !r.Remember {
		r.Password = ""
	}
	s.router = r
	b, _ := json.MarshalIndent(r, "", "  ")
	return s.write("router.json", b)
}

// write replaces a file in one step, readable by its owner only.
func (s *Store) write(name string, b []byte) error {
	f, err := os.CreateTemp(s.dir, name+"-*") // created with mode 0600
	if err != nil {
		return err
	}
	_, err = f.Write(b)
	if cerr := f.Close(); err == nil {
		err = cerr
	}
	if err == nil {
		err = os.Rename(f.Name(), filepath.Join(s.dir, name))
	}
	if err != nil {
		_ = os.Remove(f.Name())
	}
	return err
}
