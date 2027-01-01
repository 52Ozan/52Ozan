// Package router asks a home router how strongly it hears each connected device.
package router

import (
	"bytes"
	"context"
	"crypto/tls"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/cookiejar"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"time"
)

// Errors that the app explains to the person in plain words.
var (
	ErrPassword  = errors.New("the router refused the user name or password")
	ErrLocked    = errors.New("the router has locked its login for a while after too many tries")
	ErrBusy      = errors.New("somebody else is logged in to the router")
	ErrNoSignals = errors.New("the router answered but gave no signal strengths")
	ErrNotHome   = errors.New("that address is not inside the home network")
)

// Station is one device on the router's Wi-Fi.
type Station struct {
	ID   string  `json:"id"` // MAC address in lower case
	Name string  `json:"name"`
	IP   string  `json:"ip"`
	RSSI float64 `json:"rssi"` // dBm
}

// Login holds what the person typed.
type Login struct{ Address, User, Password string }

// Driver talks to one make of router.
type Driver interface {
	// Open logs in. It is called once, and again when a session has ended.
	Open(ctx context.Context, c *Client) error
	Stations(ctx context.Context, c *Client) ([]Station, error)
}

// Kind describes a supported make.
type Kind struct {
	ID, Name, User string // User is the usual login name; empty when it has to be typed
	New            func() Driver
	// Match recognises the router without logging in.
	Match func(ctx context.Context, c *Client) bool
}

// Kinds lists the supported makes.
var Kinds = []Kind{openwrt, asus, keenetic, fritz, unifi, mikrotik, zte}

// KindByID finds a make by its id.
func KindByID(id string) (Kind, bool) {
	for _, k := range Kinds {
		if k.ID == id {
			return k, true
		}
	}
	return Kind{}, false
}

// Found is the router at the home network's gateway.
type Found struct {
	Kind    string `json:"kind"` // empty when the make is not supported
	Name    string `json:"name"`
	Address string `json:"address"`
	User    string `json:"user"`
}

// Detect finds out the make of the router at an address.
func Detect(ctx context.Context, address string) Found {
	ctx, cancel := context.WithTimeout(ctx, 6*time.Second)
	defer cancel()
	base := address
	if c, err := NewClient(Login{Address: address}); err == nil {
		c.settle(ctx)
		base = c.Base
	}
	hits := make(chan int, len(Kinds))
	for i, k := range Kinds {
		go func() {
			c, err := NewClient(Login{Address: base})
			if err == nil && k.Match(ctx, c) {
				hits <- i
				return
			}
			hits <- -1
		}()
	}
	best := -1
	for range Kinds {
		if i := <-hits; i >= 0 && (best < 0 || i < best) {
			best = i
		}
	}
	if best >= 0 {
		k := Kinds[best]
		return Found{Kind: k.ID, Name: k.Name, Address: address, User: k.User}
	}
	return Found{Name: title(ctx, base), Address: address}
}

var titleTag = regexp.MustCompile(`(?is)<title[^>]*>(.*?)</title>`)

// title is the router page's own name, for makes that are not supported.
func title(ctx context.Context, address string) string {
	c, err := NewClient(Login{Address: address})
	if err != nil {
		return ""
	}
	r, err := c.Do(ctx, "GET", "/", nil, nil)
	if err != nil {
		return ""
	}
	if m := titleTag.FindSubmatch(r.Body); m != nil {
		if t := strings.Join(strings.Fields(string(m[1])), " "); len(t) < 60 {
			return t
		}
	}
	return ""
}

// Client is an HTTP client that only ever talks to the home router.
type Client struct {
	Login
	Base string // such as http://192.168.1.1
	http *http.Client
}

// Refused is a login that the router turned down, with the router's own words.
// It counts as ErrPassword, so it is never tried again by itself.
type Refused struct{ Said string }

func (r *Refused) Error() string        { return "the router refused the login: " + r.Said }
func (r *Refused) Is(target error) bool { return target == ErrPassword }

// settle finds out whether the router's pages are on http or https, unless the
// address says so. A router that forwards to https would lose a login on the way.
func (c *Client) settle(ctx context.Context) {
	if strings.Contains(c.Address, "://") {
		return
	}
	r, err := c.Do(ctx, "GET", "/", nil, nil)
	if err == nil && r.Code != http.StatusBadRequest {
		if r.At != nil && r.At.Scheme == "https" && r.At.Hostname() == c.Host() {
			c.Base = "https://" + r.At.Host
		}
		return
	}
	plain := c.Base
	c.Base = "https" + strings.TrimPrefix(c.Base, "http")
	if _, err := c.Do(ctx, "GET", "/", nil, nil); err != nil {
		c.Base = plain
	}
}

// Response is a fully read answer.
type Response struct {
	At     *url.URL // where the answer came from, after any forwarding
	Code   int
	Header http.Header
	Body   []byte
}

// NewClient prepares a client. Addresses outside the home network are refused
// so that the password can never be sent to the internet.
func NewClient(l Login) (*Client, error) {
	addr := strings.TrimRight(strings.TrimSpace(l.Address), "/")
	if addr == "" {
		return nil, ErrNotHome
	}
	if !strings.Contains(addr, "://") {
		addr = "http://" + addr
	}
	u, err := url.Parse(addr)
	if err != nil || u.Host == "" || (u.Scheme != "http" && u.Scheme != "https") {
		return nil, ErrNotHome
	}
	jar, _ := cookiejar.New(nil)
	dial := &net.Dialer{Timeout: 4 * time.Second}
	tr := &http.Transport{
		// Home routers sign their own certificates, so there is nothing to
		// check them against. The dialer below keeps this inside the home.
		TLSClientConfig: &tls.Config{InsecureSkipVerify: true},
		DialContext: func(ctx context.Context, network, address string) (net.Conn, error) {
			host, port, err := net.SplitHostPort(address)
			if err != nil {
				return nil, err
			}
			ips, err := net.DefaultResolver.LookupIPAddr(ctx, host)
			if err != nil {
				return nil, err
			}
			for _, ip := range ips {
				if Home(ip.IP) {
					return dial.DialContext(ctx, network, net.JoinHostPort(ip.String(), port))
				}
			}
			return nil, ErrNotHome
		},
		MaxIdleConnsPerHost: 2,
		IdleConnTimeout:     30 * time.Second,
	}
	c := &Client{Login: l, Base: u.Scheme + "://" + u.Host}
	c.http = &http.Client{Jar: jar, Transport: tr, Timeout: 8 * time.Second, CheckRedirect: func(r *http.Request, via []*http.Request) error {
		if len(via) > 4 || r.URL.Hostname() != u.Hostname() {
			return http.ErrUseLastResponse
		}
		return nil
	}}
	return c, nil
}

// Home reports whether an address belongs to a private network.
func Home(ip net.IP) bool { return ip.IsPrivate() || ip.IsLinkLocalUnicast() || ip.IsLoopback() }

// Host is the router's name or address without a port.
func (c *Client) Host() string { u, _ := url.Parse(c.Base); return u.Hostname() }

// Do sends a request. A path that is a full URL is used as it is.
func (c *Client) Do(ctx context.Context, method, path string, body []byte, head map[string]string) (*Response, error) {
	if !strings.Contains(path, "://") {
		path = c.Base + path
	}
	req, err := http.NewRequestWithContext(ctx, method, path, bytes.NewReader(body))
	if err != nil {
		return nil, err
	}
	for k, v := range head {
		req.Header.Set(k, v)
	}
	res, err := c.http.Do(req)
	if err != nil {
		return nil, err
	}
	defer res.Body.Close()
	data, err := io.ReadAll(io.LimitReader(res.Body, 4<<20))
	if err != nil {
		return nil, err
	}
	return &Response{At: res.Request.URL, Code: res.StatusCode, Header: res.Header, Body: data}, nil
}

// JSON sends and reads JSON.
func (c *Client) JSON(ctx context.Context, method, path string, in, out any, head map[string]string) (*Response, error) {
	var body []byte
	h := map[string]string{"Accept": "application/json"}
	if in != nil {
		body, _ = json.Marshal(in)
		h["Content-Type"] = "application/json"
	}
	for k, v := range head {
		h[k] = v
	}
	r, err := c.Do(ctx, method, path, body, h)
	if err != nil {
		return nil, err
	}
	if out != nil && r.Code < 300 {
		if err := json.Unmarshal(r.Body, out); err != nil {
			return r, fmt.Errorf("the router sent something unexpected: %w", err)
		}
	}
	return r, nil
}

// errSession means that the router wants a new login.
var errSession = errors.New("the router ended the session")

// Session keeps one router connected.
type Session struct {
	Kind   Kind
	client *Client
	driver Driver
}

// Connect logs in and checks that signal strengths come back.
func Connect(ctx context.Context, kind Kind, l Login) (*Session, []Station, error) {
	c, err := NewClient(l)
	if err != nil {
		return nil, nil, err
	}
	c.settle(ctx)
	s := &Session{Kind: kind, client: c, driver: kind.New()}
	if err := s.driver.Open(ctx, c); err != nil {
		return nil, nil, err
	}
	list, err := s.driver.Stations(ctx, c)
	if err != nil {
		s.Close()
		if errors.Is(err, errSession) {
			err = ErrPassword
		}
		return nil, nil, err
	}
	return s, tidy(list), nil
}

// Stations reads the current list and logs in again once if the session ended.
func (s *Session) Stations(ctx context.Context) ([]Station, error) {
	list, err := s.driver.Stations(ctx, s.client)
	if errors.Is(err, errSession) {
		if err = s.driver.Open(ctx, s.client); err == nil {
			list, err = s.driver.Stations(ctx, s.client)
		}
	}
	return tidy(list), err
}

// Close logs out where that matters and drops idle connections.
func (s *Session) Close() {
	if d, ok := s.driver.(interface {
		Leave(context.Context, *Client)
	}); ok {
		ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()
		d.Leave(ctx, s.client)
	}
	s.client.http.CloseIdleConnections()
}

func tidy(list []Station) []Station {
	seen, out := map[string]int{}, list[:0]
	for _, st := range list {
		st.ID = MAC(st.ID)
		if st.ID == "" || st.RSSI >= 0 || st.RSSI < -110 {
			continue
		}
		if i, ok := seen[st.ID]; ok { // listed on two bands: keep the stronger one
			if st.RSSI > out[i].RSSI {
				out[i].RSSI = st.RSSI
			}
			continue
		}
		seen[st.ID] = len(out)
		out = append(out, st)
	}
	return out
}

// MAC writes a hardware address in one form, or returns "" if it is not one.
func MAC(s string) string {
	hw, err := net.ParseMAC(strings.TrimSpace(s))
	if err != nil || len(hw) != 6 {
		return ""
	}
	return hw.String()
}

var number = regexp.MustCompile(`-?\d+(\.\d+)?`)

// dbm reads the first number in values such as -55, "-55" or "-55@6Mbps".
func dbm(v any) float64 {
	switch n := v.(type) {
	case float64:
		return n
	case string:
		f, _ := strconv.ParseFloat(number.FindString(n), 64)
		return f
	}
	return 0
}

func str(v any) string { s, _ := v.(string); return strings.TrimSpace(s) }

func first(list ...string) string {
	for _, s := range list {
		if s = strings.TrimSpace(s); s != "" && s != "*" {
			return s
		}
	}
	return ""
}

// names caches the device names, which change rarely.
type names struct {
	at   time.Time
	name map[string]string
	ip   map[string]string
}

func (n *names) refresh(load func() (name, ip map[string]string)) {
	if time.Since(n.at) < time.Minute && n.name != nil {
		return
	}
	n.at = time.Now()
	if name, ip := load(); name != nil {
		n.name, n.ip = name, ip
	}
}

func (n *names) station(mac string, rssi float64) Station {
	mac = MAC(mac)
	return Station{ID: mac, Name: n.name[mac], IP: n.ip[mac], RSSI: rssi}
}
