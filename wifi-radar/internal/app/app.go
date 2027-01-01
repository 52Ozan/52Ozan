// Package app joins the readers, the router and the browser view.
package app

import (
	"context"
	"errors"
	"net"
	"strings"
	"sync"
	"time"

	"github.com/52Ozan/52Ozan/wifi-radar/internal/router"
	"github.com/52Ozan/52Ozan/wifi-radar/internal/signal"
)

// Reading is one signal strength: when (ms), which device, dBm.
type Reading struct {
	T    int64
	ID   string
	RSSI float64
}

// SelfStatus is the state of this computer's own Wi-Fi signal.
type SelfStatus struct {
	OK      bool   `json:"ok"`
	RSSI    int    `json:"rssi"`
	Message string `json:"message"`
}

// RouterStatus is the state of the connection to the router.
type RouterStatus struct {
	Found    *router.Found `json:"found"`
	State    string        `json:"state"` // off, connecting, ok, retry, password, error
	Kind     string        `json:"kind"`
	Name     string        `json:"name"`
	Address  string        `json:"address"`
	User     string        `json:"user"`
	Remember bool          `json:"remember"`
	Message  string        `json:"message"`
}

// Status is everything the setup screens need.
type Status struct {
	Self     SelfStatus       `json:"self"`
	Router   RouterStatus     `json:"router"`
	Stations []router.Station `json:"stations"`
	Phone    PhoneStatus      `json:"phone"`
	HomeNo   int              `json:"homeNo"` // goes up when the floor plan is saved
}

const (
	selfEvery = 100 * time.Millisecond
	pollEvery = 500 * time.Millisecond
	keep      = 90 * time.Second
)

// App is the running program.
type App struct {
	store     *Store
	mu        sync.Mutex
	ring      []Reading
	subs      map[chan struct{}]bool
	st        Status
	rev       int // counts status changes
	stop      context.CancelFunc
	polls     sync.WaitGroup
	phoneWake chan struct{}
	own       map[string]bool
	ping      func(ip string)
}

// New prepares the app; Run starts it.
func New(store *Store) *App {
	a := &App{store: store, subs: map[chan struct{}]bool{}, own: ownMACs(), ping: newPinger(), phoneWake: make(chan struct{}, 1)}
	a.st.Router.State = "off"
	return a
}

// Run reads signals until the context ends.
func (a *App) Run(ctx context.Context) {
	go a.readSelf(ctx)
	go a.pingLoop(ctx)
	go func() {
		if gw := gateway(); gw != "" {
			f := router.Detect(ctx, gw)
			a.update(func(s *Status) { s.Router.Found = &f })
		}
	}()
	if s := a.store.Router(); s.Remember && s.Kind != "" {
		go a.Connect(ctx, s)
	} else if s.Kind != "" { // the login form starts filled in, except for the password
		k, _ := router.KindByID(s.Kind)
		a.update(func(st *Status) {
			st.Router.Kind, st.Router.Name, st.Router.Address, st.Router.User = s.Kind, k.Name, s.Address, s.User
		})
	}
	<-ctx.Done()
}

func (a *App) update(f func(*Status)) {
	a.mu.Lock()
	f(&a.st)
	a.rev++
	a.wake()
	a.mu.Unlock()
}

func (a *App) wake() {
	for c := range a.subs {
		select {
		case c <- struct{}{}:
		default:
		}
	}
}

func (a *App) add(list ...Reading) {
	a.mu.Lock()
	a.ring = append(a.ring, list...)
	old := time.Now().Add(-keep).UnixMilli()
	cut := 0
	for cut < len(a.ring) && a.ring[cut].T < old {
		cut++
	}
	if cut > 2000 || cut > len(a.ring)/2 {
		a.ring = append([]Reading(nil), a.ring[cut:]...)
	}
	a.wake()
	a.mu.Unlock()
}

func (a *App) readSelf(ctx context.Context) {
	var r signal.Reader
	for ctx.Err() == nil {
		var err error
		if r == nil {
			if r, err = signal.Open(); err != nil {
				r = nil
			}
			wait(ctx, 300*time.Millisecond)
		}
		v := 0
		if r != nil {
			v, err = r.Read()
		}
		if err != nil || r == nil {
			msg := ""
			if err != nil && !errors.Is(err, signal.ErrNoWifi) {
				msg = err.Error()
			}
			a.setSelf(SelfStatus{Message: msg})
			wait(ctx, 2*time.Second)
			continue
		}
		a.add(Reading{time.Now().UnixMilli(), "self", float64(v)})
		a.setSelf(SelfStatus{OK: true, RSSI: v})
		wait(ctx, selfEvery)
	}
	if r != nil {
		r.Close()
	}
}

func (a *App) setSelf(s SelfStatus) {
	a.mu.Lock()
	changed := a.st.Self.OK != s.OK || a.st.Self.Message != s.Message
	a.st.Self = s
	a.mu.Unlock()
	if changed {
		a.update(func(*Status) {})
	}
}

// Connect logs in to the router and keeps reading. It returns when the first
// attempt is decided; a refused password is never tried again by itself.
func (a *App) Connect(ctx context.Context, s RouterSettings) error {
	a.Disconnect()
	kind, ok := router.KindByID(s.Kind)
	if !ok {
		return errors.New("this make of router is not supported yet")
	}
	a.update(func(st *Status) {
		found := st.Router.Found
		st.Router = RouterStatus{Found: found, State: "connecting", Kind: kind.ID, Name: kind.Name, Address: s.Address, User: s.User, Remember: s.Remember}
	})
	first, cancelFirst := context.WithTimeout(ctx, 25*time.Second)
	defer cancelFirst()
	session, list, err := router.Connect(first, kind, router.Login{Address: s.Address, User: s.User, Password: s.Password})
	if err != nil {
		a.fail(err)
		return err
	}
	if err := a.store.SaveRouter(s); err != nil {
		a.fail(err)
		return err
	}
	run, cancel := context.WithCancel(context.WithoutCancel(ctx))
	a.mu.Lock()
	a.stop = cancel
	a.mu.Unlock()
	a.took(list)
	a.polls.Add(1)
	go func() { defer a.polls.Done(); a.poll(run, session) }()
	return nil
}

// Disconnect stops reading from the router.
func (a *App) Disconnect() {
	a.mu.Lock()
	if a.stop != nil {
		a.stop()
		a.stop = nil
	}
	a.mu.Unlock()
	left := make(chan struct{})
	go func() { a.polls.Wait(); close(left) }()
	select { // let it log out first: some routers take only one login at a time
	case <-left:
	case <-time.After(3 * time.Second):
	}
	a.update(func(s *Status) { s.Router = RouterStatus{Found: s.Router.Found, State: "off"}; s.Stations = nil })
}

func (a *App) fail(err error) {
	state := "error"
	if errors.Is(err, router.ErrPassword) || errors.Is(err, router.ErrLocked) {
		state = "password"
	}
	a.update(func(s *Status) { s.Router.State, s.Router.Message = state, plain(err) })
}

// plain turns an error into a sentence for the person.
func plain(err error) string {
	var n net.Error
	var no *router.Refused
	switch {
	case errors.As(err, &no) && no.Said != "":
		return "The router refused the login. It says: “" + short(no.Said, 160) + "”"
	case errors.Is(err, router.ErrBusy):
		return "Somebody is already logged in to the router’s page, and it takes only one at a time. Log out there or wait a few minutes, then try again."
	case errors.Is(err, router.ErrNoSignals):
		return "The login worked, but this router did not give any signal strengths." + short(strings.TrimPrefix(err.Error(), router.ErrNoSignals.Error()), 900)
	case errors.Is(err, router.ErrPassword):
		return "The router refused the user name or password. Check them and try again."
	case errors.Is(err, router.ErrLocked):
		return "The router has locked its login for a while. Wait a few minutes, then try again."
	case errors.Is(err, router.ErrNotHome):
		return "That address is not inside your home network."
	case errors.As(err, &n):
		return "The router does not answer at this address."
	}
	return "The router could not be read: " + err.Error() + "."
}

func short(s string, n int) string {
	if r := []rune(s); len(r) > n {
		return string(r[:n]) + "…"
	}
	return s
}

func (a *App) poll(ctx context.Context, s *router.Session) {
	defer s.Close()
	failed := 0
	for ctx.Err() == nil {
		start := time.Now()
		if failed == 0 {
			wait(ctx, pollEvery)
		} else {
			wait(ctx, min(time.Duration(failed)*2*time.Second, 10*time.Second))
		}
		if ctx.Err() != nil {
			return
		}
		list, err := s.Stations(ctx)
		if ctx.Err() != nil {
			return
		}
		if errors.Is(err, router.ErrPassword) || errors.Is(err, router.ErrLocked) {
			a.fail(err) // somebody changed the password: wait for the person
			return
		}
		if err != nil {
			failed++
			a.update(func(st *Status) {
				st.Router.State, st.Router.Message = "retry", "The router stopped answering. Trying again by itself."
			})
			continue
		}
		failed = 0
		a.took(list)
		if d := pollEvery - time.Since(start); d > 0 {
			wait(ctx, d)
		}
	}
}

func (a *App) took(list []router.Station) {
	now := time.Now().UnixMilli()
	a.mu.Lock()
	self := a.st.Self.OK
	a.mu.Unlock()
	var out []router.Station
	var rs []Reading
	for _, s := range list {
		if a.own[s.ID] {
			if self {
				continue // read directly and much faster as "self"
			}
			s.Name = "This computer"
		}
		out = append(out, s)
		rs = append(rs, Reading{now, s.ID, s.RSSI})
	}
	a.add(rs...)
	a.mu.Lock()
	changed := a.st.Router.State != "ok" || len(out) != len(a.st.Stations)
	for i := 0; !changed && i < len(out); i++ {
		changed = out[i].ID != a.st.Stations[i].ID || out[i].Name != a.st.Stations[i].Name
	}
	a.st.Stations, a.st.Router.State, a.st.Router.Message = out, "ok", ""
	if len(out) == 0 {
		a.st.Router.Message = "The router answers but lists no Wi-Fi device with a signal strength."
	}
	a.mu.Unlock()
	if changed {
		a.update(func(*Status) {})
	}
}

// pingLoop keeps placed devices talking, because many routers measure a
// device's signal only when it sends something.
func (a *App) pingLoop(ctx context.Context) {
	for ctx.Err() == nil {
		placed := a.store.Placed()
		a.mu.Lock()
		var ips []string
		for _, s := range a.st.Stations {
			if placed[s.ID] && router.Home(net.ParseIP(s.IP)) {
				ips = append(ips, s.IP)
			}
		}
		a.mu.Unlock()
		for _, ip := range ips {
			a.ping(ip)
		}
		wait(ctx, 250*time.Millisecond)
	}
}

func wait(ctx context.Context, d time.Duration) {
	t := time.NewTimer(d)
	defer t.Stop()
	select {
	case <-ctx.Done():
	case <-t.C:
	}
}

func ownMACs() map[string]bool {
	out := map[string]bool{}
	ifs, _ := net.Interfaces()
	for _, i := range ifs {
		if m := router.MAC(i.HardwareAddr.String()); m != "" {
			out[m] = true
		}
	}
	return out
}
