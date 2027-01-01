package router

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"encoding/xml"
	"errors"
	"fmt"
	"html"
	"net/url"
	"regexp"
	"slices"
	"strings"
	"time"
)

// ---- ZTE: boxes that internet providers hand out ----
//
// Firmware differs by model and provider. The login is the same everywhere,
// but the signal strengths stand in different places, so the driver looks in
// every known place once and stays with the one that lists the most devices.

var zte = Kind{ID: "zte", Name: "ZTE", User: "admin", New: func() Driver { return &zteDriver{at: -1} },
	Match: func(ctx context.Context, c *Client) bool { return zteEntry(ctx, c) != nil }}

// ztePlaces are a page of the router and the tables that the page reads. The
// router answers for a table only after its page was opened.
var ztePlaces = []struct {
	view string
	data []string
}{
	{"localNetStatus", []string{"accessdev_ssiddev_lua.lua"}},
	{"localNetStatus", []string{"wlan_client_stat_lua.lua"}},
	{"mmTopology&Menu3Location=0", nil}, // the network map, see zteDriver.netmap
	{"homePage", []string{"wlan_homepage_lua.lua&InstNum=1000", "accessdev_homepage_lua.lua&InstNum=1000"}},
}

type zteDriver struct {
	at     int // the place in use, or -1 before the first look
	guid   int64
	page   string // the page opened last
	action string // how the network map is asked for one node's devices
	nodes  []string
	asked  time.Time
}

func (d *zteDriver) get(ctx context.Context, c *Client, kind, tag string) (*Response, error) {
	d.guid++
	return c.Do(ctx, "GET", fmt.Sprintf("/?_type=%s&_tag=%s&_=%d", kind, tag, time.Now().UnixMilli()+d.guid), nil, zteHead(c))
}

func zteHead(c *Client) map[string]string {
	return map[string]string{"Referer": c.Base + "/", "X-Requested-With": "XMLHttpRequest"}
}

type zteLogin struct {
	Locking   any    `json:"lockingTime"`
	Token     string `json:"sess_token"`
	Error     string `json:"loginErrMsg"`
	ErrorType string `json:"loginErrType"`
}

// zteEntry asks for the start of a login. It is nil if this is no ZTE.
func zteEntry(ctx context.Context, c *Client) *zteLogin {
	for {
		r, err := c.Do(ctx, "GET", "/?_type=loginData&_tag=login_entry", nil, nil)
		var l zteLogin
		if err == nil && strings.Contains(string(r.Body), "sess_token") && json.Unmarshal(r.Body, &l) == nil {
			return &l
		}
		if !strings.HasPrefix(c.Base, "http://") || strings.Count(c.Base, ":") > 1 {
			return nil
		}
		c.Base = "https" + strings.TrimPrefix(c.Base, "http") // some firmware answers only there
	}
}

func (d *zteDriver) Open(ctx context.Context, c *Client) error {
	d.page = ""
	entry := zteEntry(ctx, c)
	if entry == nil {
		return errors.New("the router's login page is not one of a ZTE")
	}
	if dbm(entry.Locking) != 0 || entry.Token == "" {
		return ErrLocked
	}
	r, err := d.get(ctx, c, "loginData", "login_token")
	if err != nil {
		return err
	}
	var token struct {
		Text string `xml:",chardata"`
	}
	if xml.Unmarshal(r.Body, &token) != nil || strings.TrimSpace(token.Text) == "" {
		return errors.New("the router's login answered with something unexpected")
	}
	sum := sha256.Sum256([]byte(c.Password + strings.TrimSpace(token.Text)))
	form := url.Values{"action": {"login"}, "Password": {hex.EncodeToString(sum[:])}, "Username": {c.User}, "_sessionTOKEN": {entry.Token}}
	if r, err = d.post(ctx, c, "login_entry", form); err != nil {
		return err
	}
	var l zteLogin
	if json.Unmarshal(r.Body, &l) != nil {
		return errors.New("the router's login answered with something unexpected")
	}
	switch {
	case strings.Contains(l.ErrorType, "exceed_max_user"):
		return ErrBusy
	case dbm(l.Locking) != 0:
		return ErrLocked
	case l.Error != "":
		return &Refused{Said: html.UnescapeString(l.Error)}
	}
	_, err = c.Do(ctx, "GET", "/", nil, nil)
	return err
}

func (d *zteDriver) post(ctx context.Context, c *Client, tag string, form url.Values) (*Response, error) {
	h := zteHead(c)
	h["Content-Type"] = "application/x-www-form-urlencoded"
	return c.Do(ctx, "POST", "/?_type=loginData&_tag="+tag, []byte(form.Encode()), h)
}

// Leave logs out. Some firmware lets in only one person at a time, and a login
// left open would lock out the owner.
func (d *zteDriver) Leave(ctx context.Context, c *Client) {
	r, err := d.post(ctx, c, "logout_entry", url.Values{"IF_LogOff": {"1"}})
	var a struct {
		Done *bool `json:"need_refresh"`
	}
	if err != nil || json.Unmarshal(r.Body, &a) != nil || a.Done == nil || *a.Done {
		return
	}
	if e := zteEntry(ctx, c); e != nil { // refused: this firmware wants a fresh token
		_, _ = d.post(ctx, c, "logout_entry", url.Values{"IF_LogOff": {"1"}, "_sessionTOKEN": {e.Token}})
	}
}

func (d *zteDriver) Stations(ctx context.Context, c *Client) ([]Station, error) {
	if d.at >= 0 {
		t, err := d.look(ctx, c, d.at)
		if err != nil {
			return nil, err
		}
		if !t.answered {
			return nil, errSession
		}
		return t.stations(), nil
	}
	best, seen := 0, []string{}
	var list []Station
	for i := range ztePlaces {
		t, err := d.look(ctx, c, i)
		if err != nil {
			return nil, err
		}
		seen = append(seen, t.seen...)
		if l := t.stations(); len(l) > best {
			best, list, d.at = len(l), l, i
		}
	}
	if d.at < 0 {
		// The names help to add this firmware. They say nothing about the home.
		return nil, fmt.Errorf("%w [%s]", ErrNoSignals, strings.Join(seen, "; "))
	}
	return list, nil
}

// look reads one place, opening its page first if the router asks for that.
func (d *zteDriver) look(ctx context.Context, c *Client, i int) (*zteTable, error) {
	p, t := ztePlaces[i], &zteTable{rows: map[string]*zteRow{}}
	for again := range 2 {
		if d.page != p.view && (again == 1 || d.at < 0) {
			r, err := d.get(ctx, c, "menuView", p.view)
			if err != nil {
				return nil, err
			}
			d.page = p.view
			if m := zteAction.FindSubmatch(r.Body); m != nil {
				d.action = string(m[1])
			}
		}
		if p.data == nil {
			if err := d.netmap(ctx, c, t); err != nil {
				return nil, err
			}
		}
		for _, tag := range p.data {
			r, err := d.get(ctx, c, "menuData", tag)
			if err != nil {
				return nil, err
			}
			t.xml(strings.SplitN(tag, "&", 2)[0], r)
		}
		if t.answered {
			return t, nil
		}
		d.page = "" // the session may have moved on: open the page again
	}
	return t, nil
}

var zteAction = regexp.MustCompile(`ParentID=[^;\n]{0,80}?&Action=(Get\w+)`)

// netmap reads the network map: first its nodes (the router and any repeaters),
// then the devices of each node.
func (d *zteDriver) netmap(ctx context.Context, c *Client, t *zteTable) error {
	if len(d.nodes) == 0 || time.Since(d.asked) > time.Minute {
		r, err := d.get(ctx, c, "menuData", "topo_lua.lua")
		if err != nil {
			return err
		}
		var top map[string]any
		if json.Unmarshal(r.Body, &top) != nil {
			t.seen = append(t.seen, "topo_lua.lua: "+zteProblem(r))
			return nil
		}
		t.json("topo_lua.lua", top)
		d.nodes, d.asked = nil, time.Now()
		for k, layer := range top {
			if strings.HasPrefix(k, "agentlay") {
				each(layer, func(o map[string]any) {
					if m := MAC(str(o["MacAddr"])); m != "" && !slices.Contains(d.nodes, m) {
						d.nodes = append(d.nodes, m)
					}
				})
			}
		}
	}
	for _, node := range d.nodes {
		for _, action := range []string{d.action, "GetPopData"} {
			if action == "" {
				continue
			}
			r, err := d.get(ctx, c, "menuData", "topo_lua.lua&ParentID="+node+"&Action="+action)
			if err != nil {
				return err
			}
			var part map[string]any
			if json.Unmarshal(r.Body, &part) != nil {
				d.nodes = nil
				t.answered = false
				t.seen = append(t.seen, action+": "+zteProblem(r))
				return nil
			}
			if t.json(action, part) {
				d.action = action
				break
			}
		}
	}
	return nil
}

func zteProblem(r *Response) string {
	if strings.Contains(string(r.Body), "SessionTimeout") {
		return "closed"
	}
	return fmt.Sprintf("answer %d", r.Code)
}

// zteTable gathers what the router says about each device. One firmware keeps
// names and signal strengths in two lists, so rows are joined by address.
type zteTable struct {
	rows     map[string]*zteRow
	answered bool
	seen     []string // names of lists and fields, for an unknown firmware
}

type zteRow struct {
	name, ip string
	rssi     float64
}

func (t *zteTable) add(f map[string]string) bool {
	id := MAC(first(f["macaddress"], f["admacaddress"], f["macaddr"]))
	if id == "" || f["active"] == "0" {
		return false
	}
	w := t.rows[id]
	if w == nil {
		w = &zteRow{}
		t.rows[id] = w
	}
	w.name = first(w.name, f["aliasname2"], f["hostname"])
	w.ip = first(w.ip, f["ipaddress"], f["ipaddr"])
	v := dbm(f["rssi"])
	if v > 0 && v < 95 { // some chips count up from the noise, at about -95 dBm
		v -= 95
	}
	if v < 0 && (w.rssi == 0 || v > w.rssi) {
		w.rssi = v
	}
	return v < 0
}

func (t *zteTable) stations() (list []Station) {
	for id, w := range t.rows {
		if w.rssi < 0 {
			list = append(list, Station{ID: id, Name: w.name, IP: w.ip, RSSI: w.rssi})
		}
	}
	slices.SortFunc(list, func(a, b Station) int { return strings.Compare(a.ID, b.ID) })
	return list
}

// xml reads every list of an answer, whatever the list is called.
func (t *zteTable) xml(tag string, r *Response) {
	var root struct {
		XMLName xml.Name
		Error   string `xml:"IF_ERRORSTR"`
		Lists   []struct {
			XMLName xml.Name
			Rows    []struct {
				Names  []string `xml:"ParaName"`
				Values []string `xml:"ParaValue"`
			} `xml:"Instance"`
		} `xml:",any"`
	}
	if r.Code != 200 || xml.Unmarshal(r.Body, &root) != nil || root.XMLName.Local != "ajax_response_xml_root" || root.Error == "SessionTimeout" {
		t.seen = append(t.seen, tag+": "+zteProblem(r))
		return
	}
	t.answered = true
	said := tag + ":"
	for _, l := range root.Lists {
		for n, row := range l.Rows {
			f := map[string]string{}
			for i := range min(len(row.Names), len(row.Values)) {
				f[strings.ToLower(strings.TrimSpace(row.Names[i]))] = strings.TrimSpace(row.Values[i])
			}
			t.add(f)
			if n == 0 {
				said += " " + l.XMLName.Local + "(" + strings.Join(row.Names, ",") + ")"
			}
		}
	}
	t.seen = append(t.seen, said)
}

// json reads every device in a part of the network map. Devices on a cable are
// left out. It reports whether any signal strength came.
func (t *zteTable) json(tag string, part map[string]any) (signals bool) {
	t.answered = true
	said := tag + ":"
	for k, v := range part {
		if k == "lan" || k == "master" || k == "controllerData" {
			continue
		}
		told := false
		each(v, func(o map[string]any) {
			f, names := map[string]string{}, []string{}
			for name, x := range o {
				switch x := x.(type) {
				case string:
					f[strings.ToLower(name)] = html.UnescapeString(strings.TrimSpace(x))
				case float64:
					f[strings.ToLower(name)] = fmt.Sprint(x)
				default:
					continue
				}
				names = append(names, name)
			}
			if t.add(f) {
				signals = true
			}
			if !told && len(names) > 0 {
				slices.Sort(names)
				said, told = said+" "+k+"("+strings.Join(names, ",")+")", true
			}
		})
	}
	t.seen = append(t.seen, said)
	return signals
}

// each calls f for every object inside v, at any depth.
func each(v any, f func(map[string]any)) {
	switch v := v.(type) {
	case []any:
		for _, x := range v {
			each(x, f)
		}
	case map[string]any:
		f(v)
		for _, x := range v {
			each(x, f)
		}
	}
}
