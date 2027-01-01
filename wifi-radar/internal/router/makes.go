package router

import (
	"context"
	"crypto/md5"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"encoding/xml"
	"fmt"
	"net/url"
	"regexp"
	"strings"
	"time"
)

// ---- OpenWrt: JSON over /ubus ----

var openwrt = Kind{ID: "openwrt", Name: "OpenWrt", User: "root", New: func() Driver { return &openwrtDriver{} },
	Match: func(ctx context.Context, c *Client) bool {
		r, err := c.JSON(ctx, "POST", "/ubus", map[string]any{"jsonrpc": "2.0", "id": 1, "method": "list", "params": []any{noSession, "session"}}, nil, nil)
		return err == nil && r.Code == 200 && strings.Contains(string(r.Body), `"jsonrpc"`)
	}}

const noSession = "00000000000000000000000000000000"

type openwrtDriver struct {
	session string
	names   names
}

func (d *openwrtDriver) call(ctx context.Context, c *Client, object, method string, args, out any) error {
	var res struct {
		Result []json.RawMessage `json:"result"`
		Error  *struct {
			Code int `json:"code"`
		} `json:"error"`
	}
	r, err := c.JSON(ctx, "POST", "/ubus", map[string]any{"jsonrpc": "2.0", "id": 1, "method": "call", "params": []any{d.session, object, method, args}}, &res, nil)
	if err != nil {
		return err
	}
	if r.Code != 200 {
		return fmt.Errorf("the router answered with error %d", r.Code)
	}
	if res.Error != nil {
		if res.Error.Code == -32002 {
			return errSession
		}
		return fmt.Errorf("the router answered with error %d", res.Error.Code)
	}
	var code int
	if len(res.Result) > 0 {
		_ = json.Unmarshal(res.Result[0], &code)
	}
	if code == 6 {
		return errSession
	}
	if code != 0 || len(res.Result) < 2 {
		return fmt.Errorf("the router cannot answer %s %s (code %d)", object, method, code)
	}
	return json.Unmarshal(res.Result[1], out)
}

func (d *openwrtDriver) Open(ctx context.Context, c *Client) error {
	d.session = noSession
	var out struct {
		Session string `json:"ubus_rpc_session"`
	}
	err := d.call(ctx, c, "session", "login", map[string]string{"username": first(c.User, "root"), "password": c.Password}, &out)
	if err == errSession || (err == nil && out.Session == "") {
		return ErrPassword
	}
	d.session = out.Session
	return err
}

func (d *openwrtDriver) Stations(ctx context.Context, c *Client) ([]Station, error) {
	var devs struct {
		Devices []string `json:"devices"`
	}
	if err := d.call(ctx, c, "iwinfo", "devices", map[string]any{}, &devs); err != nil {
		return nil, err
	}
	d.names.refresh(func() (map[string]string, map[string]string) {
		var hints map[string]struct {
			IPs  []string `json:"ipaddrs"`
			Name string   `json:"name"`
		}
		if d.call(ctx, c, "luci-rpc", "getHostHints", map[string]any{}, &hints) != nil {
			return nil, nil
		}
		name, ip := map[string]string{}, map[string]string{}
		for mac, h := range hints {
			name[MAC(mac)] = strings.TrimSuffix(h.Name, ".lan")
			if len(h.IPs) > 0 {
				ip[MAC(mac)] = h.IPs[0]
			}
		}
		return name, ip
	})
	var list []Station
	for _, dev := range devs.Devices {
		var assoc struct {
			Results []struct {
				MAC    string  `json:"mac"`
				Signal float64 `json:"signal"`
			} `json:"results"`
		}
		if err := d.call(ctx, c, "iwinfo", "assoclist", map[string]string{"device": dev}, &assoc); err != nil {
			continue
		}
		for _, a := range assoc.Results {
			list = append(list, d.names.station(a.MAC, a.Signal))
		}
	}
	return list, nil
}

// ---- ASUS: token login, appGet.cgi ----

var asus = Kind{ID: "asus", Name: "ASUS", User: "admin", New: func() Driver { return &asusDriver{} },
	Match: func(ctx context.Context, c *Client) bool {
		r, err := c.Do(ctx, "GET", "/Main_Login.asp", nil, nil)
		return err == nil && r.Code == 200 && strings.Contains(strings.ToLower(string(r.Body)), "asus")
	}}

type asusDriver struct {
	token string
	names names
	live  bool // the per-radio list works, which is fresher than the client list
	tried bool
}

func (d *asusDriver) head() map[string]string {
	h := map[string]string{"User-Agent": "asusrouter-Android-DUTUtil-1.0.0.245", "Content-Type": "application/x-www-form-urlencoded"}
	if d.token != "" {
		h["Cookie"] = "asus_token=" + d.token
	}
	return h
}

func (d *asusDriver) Open(ctx context.Context, c *Client) error {
	d.token = ""
	auth := base64.StdEncoding.EncodeToString([]byte(first(c.User, "admin") + ":" + c.Password))
	r, err := c.Do(ctx, "POST", "/login.cgi", []byte("login_authorization="+url.QueryEscape(auth)), d.head())
	if err != nil {
		return err
	}
	var out map[string]any
	if json.Unmarshal(r.Body, &out) != nil {
		return fmt.Errorf("the router's login answered with something unexpected")
	}
	if d.token = str(out["asus_token"]); d.token != "" {
		return nil
	}
	if fmt.Sprint(out["error_status"]) == "7" {
		return ErrLocked
	}
	return ErrPassword
}

func (d *asusDriver) hook(ctx context.Context, c *Client, hook string) ([]byte, error) {
	r, err := c.Do(ctx, "POST", "/appGet.cgi", []byte("hook="+hook), d.head())
	if err != nil {
		return nil, err
	}
	if r.Code != 200 || strings.Contains(string(r.Body), `"error_status"`) || strings.Contains(string(r.Body), "Main_Login.asp") {
		return nil, errSession
	}
	return r.Body, nil
}

// Entries look like "AA:BB:CC:DD:EE:FF": ["Yes", "Yes", "-55"] or the MAC as the
// first list item, depending on the firmware.
var asusRadio = regexp.MustCompile(`(?i)"([0-9a-f]{2}(?::[0-9a-f]{2}){5})"[^\]]*?"?(-\d{2,3})"?`)

func (d *asusDriver) Stations(ctx context.Context, c *Client) ([]Station, error) {
	fallback := map[string]float64{}
	load := func() (map[string]string, map[string]string) {
		body, err := d.hook(ctx, c, "get_clientlist()")
		var out struct {
			List map[string]json.RawMessage `json:"get_clientlist"`
		}
		if err != nil || json.Unmarshal(body, &out) != nil {
			return nil, nil
		}
		name, ip := map[string]string{}, map[string]string{}
		for mac, raw := range out.List {
			var e map[string]any
			if MAC(mac) == "" || json.Unmarshal(raw, &e) != nil {
				continue
			}
			name[MAC(mac)], ip[MAC(mac)] = first(str(e["nickName"]), str(e["name"]), str(e["vendor"])), str(e["ip"])
			if v := dbm(e["rssi"]); v < 0 && fmt.Sprint(e["isOnline"]) != "0" && fmt.Sprint(e["isWL"]) != "0" {
				fallback[MAC(mac)] = v
			}
		}
		return name, ip
	}
	if d.live || !d.tried {
		d.tried = true
		body, err := d.hook(ctx, c, "wl_sta_list_2g();wl_sta_list_5g();")
		if err != nil {
			return nil, err
		}
		d.names.refresh(load)
		var list []Station
		for _, m := range asusRadio.FindAllSubmatch(body, -1) {
			list = append(list, d.names.station(string(m[1]), dbm(string(m[2]))))
		}
		if d.live = d.live || len(list) > 0; d.live {
			return list, nil
		}
	}
	d.names.at = time.Time{}
	if d.names.refresh(load); d.names.name == nil {
		return nil, errSession
	}
	var list []Station
	for mac, v := range fallback {
		list = append(list, d.names.station(mac, v))
	}
	return list, nil
}

// ---- Keenetic: challenge login, /rci ----

var keenetic = Kind{ID: "keenetic", Name: "Keenetic", User: "admin", New: func() Driver { return &keeneticDriver{} },
	Match: func(ctx context.Context, c *Client) bool {
		r, err := c.Do(ctx, "GET", "/auth", nil, nil)
		return err == nil && r.Header.Get("X-NDM-Challenge") != ""
	}}

type keeneticDriver struct{ names names }

func (d *keeneticDriver) Open(ctx context.Context, c *Client) error {
	r, err := c.Do(ctx, "GET", "/auth", nil, nil)
	if err != nil {
		return err
	}
	if r.Code == 200 {
		return nil
	}
	user := first(c.User, "admin")
	inner := md5.Sum([]byte(user + ":" + r.Header.Get("X-NDM-Realm") + ":" + c.Password))
	outer := sha256.Sum256([]byte(r.Header.Get("X-NDM-Challenge") + hex.EncodeToString(inner[:])))
	r, err = c.JSON(ctx, "POST", "/auth", map[string]string{"login": user, "password": hex.EncodeToString(outer[:])}, nil, nil)
	if err != nil {
		return err
	}
	if r.Code != 200 {
		return ErrPassword
	}
	return nil
}

func (d *keeneticDriver) Stations(ctx context.Context, c *Client) ([]Station, error) {
	var out struct {
		Station []map[string]any `json:"station"`
	}
	r, err := c.JSON(ctx, "GET", "/rci/show/associations", nil, &out, nil)
	if err != nil {
		return nil, err
	}
	if r.Code == 401 || r.Code == 403 {
		return nil, errSession
	}
	d.names.refresh(func() (map[string]string, map[string]string) {
		var hot struct {
			Host []map[string]any `json:"host"`
		}
		if _, err := c.JSON(ctx, "GET", "/rci/show/ip/hotspot", nil, &hot, nil); err != nil {
			return nil, nil
		}
		name, ip := map[string]string{}, map[string]string{}
		for _, h := range hot.Host {
			mac := MAC(str(h["mac"]))
			name[mac], ip[mac] = first(str(h["name"]), str(h["hostname"])), str(h["ip"])
		}
		return name, ip
	})
	var list []Station
	for _, s := range out.Station {
		list = append(list, d.names.station(str(s["mac"]), dbm(s["rssi"])))
	}
	return list, nil
}

// ---- FRITZ!Box: TR-064 ----

var fritz = Kind{ID: "fritz", Name: "FRITZ!Box", New: func() Driver { return &fritzDriver{} },
	Match: func(ctx context.Context, c *Client) bool {
		r, err := c.Do(ctx, "GET", "http://"+c.Host()+":49000/tr64desc.xml", nil, nil)
		return err == nil && r.Code == 200 && strings.Contains(string(r.Body), "FRITZ!")
	}}

type fritzDriver struct {
	port  string // tests use their own
	names names
	nonce map[string]string
}

func (d *fritzDriver) call(ctx context.Context, c *Client, path, service, action, args string) (map[string]string, error) {
	at := "http://" + c.Host() + ":" + first(d.port, "49000") + path
	body := []byte(`<?xml version="1.0" encoding="utf-8"?><s:Envelope s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/" xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><u:` + action + ` xmlns:u="` + service + `">` + args + `</u:` + action + `></s:Body></s:Envelope>`)
	head := map[string]string{"Content-Type": `text/xml; charset="utf-8"`, "SOAPAction": service + "#" + action}
	for try := 0; ; try++ {
		if d.nonce != nil {
			head["Authorization"] = digest(d.nonce, c.User, c.Password, "POST", path)
		}
		r, err := c.Do(ctx, "POST", at, body, head)
		if err != nil {
			return nil, err
		}
		if r.Code == 401 {
			if try > 0 {
				return nil, ErrPassword
			}
			d.nonce = challenge(r.Header.Get("WWW-Authenticate"))
			continue
		}
		if r.Code != 200 {
			return nil, fmt.Errorf("the router answered with error %d", r.Code)
		}
		return leaves(r.Body), nil
	}
}

func (d *fritzDriver) Open(ctx context.Context, c *Client) error {
	_, err := d.call(ctx, c, "/upnp/control/wlanconfig1", "urn:dslforum-org:service:WLANConfiguration:1", "GetTotalAssociations", "")
	return err
}

func (d *fritzDriver) Stations(ctx context.Context, c *Client) ([]Station, error) {
	d.names.refresh(func() (map[string]string, map[string]string) {
		const hosts = "urn:dslforum-org:service:Hosts:1"
		n, err := d.call(ctx, c, "/upnp/control/hosts", hosts, "GetHostNumberOfEntries", "")
		if err != nil {
			return nil, nil
		}
		name, ip, count := map[string]string{}, map[string]string{}, int(dbm(n["NewHostNumberOfEntries"]))
		for i := range min(count, 80) {
			if h, err := d.call(ctx, c, "/upnp/control/hosts", hosts, "GetGenericHostEntry", fmt.Sprintf("<NewIndex>%d</NewIndex>", i)); err == nil {
				name[MAC(h["NewMACAddress"])], ip[MAC(h["NewMACAddress"])] = h["NewHostName"], h["NewIPAddress"]
			}
		}
		return name, ip
	})
	var list []Station
	for radio := 1; radio <= 3; radio++ {
		path, service := fmt.Sprintf("/upnp/control/wlanconfig%d", radio), fmt.Sprintf("urn:dslforum-org:service:WLANConfiguration:%d", radio)
		n, err := d.call(ctx, c, path, service, "GetTotalAssociations", "")
		if err != nil {
			if radio == 1 {
				return nil, err
			}
			break // no such radio
		}
		for i := range int(dbm(n["NewTotalAssociations"])) {
			s, err := d.call(ctx, c, path, service, "GetGenericAssociatedDeviceInfo", fmt.Sprintf("<NewAssociatedDeviceIndex>%d</NewAssociatedDeviceIndex>", i))
			if err != nil {
				break // somebody left in between
			}
			// The value is a percentage; the movement shows in its changes.
			st := d.names.station(s["NewAssociatedDeviceMACAddress"], -95+0.6*dbm(s["NewX_AVM-DE_SignalStrength"]))
			st.IP = first(st.IP, s["NewAssociatedDeviceIPAddress"])
			list = append(list, st)
		}
	}
	return list, nil
}

// leaves collects the text of every element that has no children.
func leaves(body []byte) map[string]string {
	out, name := map[string]string{}, ""
	for dec := xml.NewDecoder(strings.NewReader(string(body))); ; {
		t, err := dec.Token()
		if err != nil {
			return out
		}
		switch t := t.(type) {
		case xml.StartElement:
			name = t.Name.Local
		case xml.CharData:
			if name != "" {
				out[name] += strings.TrimSpace(string(t))
			}
		case xml.EndElement:
			name = ""
		}
	}
}

var pair = regexp.MustCompile(`(\w+)=(?:"([^"]*)"|([^\s,]+))`)

func challenge(head string) map[string]string {
	out := map[string]string{}
	for _, m := range pair.FindAllStringSubmatch(head, -1) {
		out[strings.ToLower(m[1])] = m[2] + m[3]
	}
	return out
}

func digest(ch map[string]string, user, password, method, uri string) string {
	h := func(s string) string { m := md5.Sum([]byte(s)); return hex.EncodeToString(m[:]) }
	raw := make([]byte, 8)
	_, _ = rand.Read(raw)
	cnonce, nc := hex.EncodeToString(raw), "00000001"
	a1, a2 := h(user+":"+ch["realm"]+":"+password), h(method+":"+uri)
	out := fmt.Sprintf(`Digest username="%s", realm="%s", nonce="%s", uri="%s"`, user, ch["realm"], ch["nonce"], uri)
	if strings.Contains(ch["qop"], "auth") {
		out += fmt.Sprintf(`, qop=auth, nc=%s, cnonce="%s", response="%s"`, nc, cnonce, h(a1+":"+ch["nonce"]+":"+nc+":"+cnonce+":auth:"+a2))
	} else {
		out += fmt.Sprintf(`, response="%s"`, h(a1+":"+ch["nonce"]+":"+a2))
	}
	if ch["opaque"] != "" {
		out += fmt.Sprintf(`, opaque="%s"`, ch["opaque"])
	}
	return out + `, algorithm=MD5`
}

// ---- UniFi: gateway with its own controller, or a controller on its own ----

var unifi = Kind{ID: "unifi", Name: "UniFi", New: func() Driver { return &unifiDriver{} },
	Match: func(ctx context.Context, c *Client) bool {
		r, err := c.Do(ctx, "GET", "https://"+strings.TrimPrefix(strings.TrimPrefix(c.Base, "http://"), "https://")+"/", nil, nil)
		return err == nil && strings.Contains(string(r.Body), "UniFi")
	}}

type unifiDriver struct{ base, prefix, csrf string }

func (d *unifiDriver) Open(ctx context.Context, c *Client) error {
	d.base = "https://" + c.Host()
	if strings.HasPrefix(c.Base, "https://") || strings.Count(c.Base, ":") > 1 {
		d.base = c.Base
	}
	login := map[string]any{"username": c.User, "password": c.Password, "remember": true}
	d.prefix = "/proxy/network"
	r, err := c.JSON(ctx, "POST", d.base+"/api/auth/login", login, nil, nil)
	if err == nil && r.Code == 404 {
		d.prefix = ""
		r, err = c.JSON(ctx, "POST", d.base+"/api/login", login, nil, nil)
	}
	if err != nil {
		return err
	}
	switch {
	case r.Code == 429:
		return ErrLocked
	case r.Code >= 400:
		return ErrPassword
	}
	d.csrf = r.Header.Get("X-CSRF-Token")
	return nil
}

func (d *unifiDriver) Stations(ctx context.Context, c *Client) ([]Station, error) {
	var out struct {
		Data []map[string]any `json:"data"`
	}
	r, err := c.JSON(ctx, "GET", d.base+d.prefix+"/api/s/default/stat/sta", nil, &out, map[string]string{"X-CSRF-Token": d.csrf})
	if err != nil {
		return nil, err
	}
	if r.Code == 401 || r.Code == 403 {
		return nil, errSession
	}
	var list []Station
	for _, s := range out.Data {
		if wired, _ := s["is_wired"].(bool); wired {
			continue
		}
		list = append(list, Station{ID: str(s["mac"]), Name: first(str(s["name"]), str(s["hostname"])), IP: str(s["ip"]), RSSI: dbm(s["signal"])})
	}
	return list, nil
}

// ---- MikroTik: REST interface of RouterOS 7 ----

var mikrotik = Kind{ID: "mikrotik", Name: "MikroTik", User: "admin", New: func() Driver { return &mikrotikDriver{} },
	Match: func(ctx context.Context, c *Client) bool {
		r, err := c.Do(ctx, "GET", "/", nil, nil)
		return err == nil && (strings.Contains(string(r.Body), "RouterOS") || strings.Contains(string(r.Body), "webfig"))
	}}

type mikrotikDriver struct {
	table string
	names names
}

func (d *mikrotikDriver) get(ctx context.Context, c *Client, path string) ([]map[string]any, error) {
	var out []map[string]any
	auth := base64.StdEncoding.EncodeToString([]byte(first(c.User, "admin") + ":" + c.Password))
	r, err := c.JSON(ctx, "GET", "/rest"+path, nil, &out, map[string]string{"Authorization": "Basic " + auth})
	if err != nil {
		return nil, err
	}
	if r.Code == 401 {
		return nil, ErrPassword
	}
	if r.Code != 200 {
		return nil, fmt.Errorf("the router answered with error %d", r.Code)
	}
	return out, nil
}

func (d *mikrotikDriver) Open(ctx context.Context, c *Client) error {
	var last error = ErrNoSignals
	for _, t := range []string{"/interface/wifi/registration-table", "/interface/wireless/registration-table", "/interface/wifiwave2/registration-table", "/caps-man/registration-table"} {
		list, err := d.get(ctx, c, t)
		if err == ErrPassword {
			return err
		}
		if err == nil && (d.table == "" || len(list) > 0) {
			d.table, last = t, nil
			if len(list) > 0 {
				break
			}
		} else if err != nil && d.table == "" {
			last = err
		}
	}
	return last
}

func (d *mikrotikDriver) Stations(ctx context.Context, c *Client) ([]Station, error) {
	rows, err := d.get(ctx, c, d.table)
	if err != nil {
		return nil, err
	}
	d.names.refresh(func() (map[string]string, map[string]string) {
		leases, err := d.get(ctx, c, "/ip/dhcp-server/lease")
		if err != nil {
			return nil, nil
		}
		name, ip := map[string]string{}, map[string]string{}
		for _, l := range leases {
			mac := MAC(str(l["mac-address"]))
			name[mac], ip[mac] = first(str(l["comment"]), str(l["host-name"])), first(str(l["active-address"]), str(l["address"]))
		}
		return name, ip
	})
	var list []Station
	for _, r := range rows {
		v := 0.0
		for _, k := range []string{"signal", "signal-strength", "rx-signal"} {
			if v == 0 {
				v = dbm(r[k])
			}
		}
		list = append(list, d.names.station(str(r["mac-address"]), v))
	}
	return list, nil
}

// ---- ZTE: boxes that internet providers hand out ----

var zte = Kind{ID: "zte", Name: "ZTE", New: func() Driver { return &zteDriver{} },
	Match: func(ctx context.Context, c *Client) bool {
		r, err := c.Do(ctx, "GET", "/?_type=loginData&_tag=login_entry", nil, nil)
		return err == nil && strings.Contains(string(r.Body), "sess_token")
	}}

type zteDriver struct {
	table int
	guid  int64
}

var zteTables = []struct{ tag, node string }{
	{"wlan_client_stat_lua.lua", "OBJ_WLAN_AD_ID"},
	{"accessdev_ssiddev_lua.lua", "OBJ_ACCESSDEV_ID"},
}

func (d *zteDriver) get(ctx context.Context, c *Client, kind, tag string) (*Response, error) {
	d.guid++
	return c.Do(ctx, "GET", fmt.Sprintf("/?_type=%s&_tag=%s&_=%d", kind, tag, time.Now().UnixMilli()+d.guid), nil, nil)
}

func (d *zteDriver) Open(ctx context.Context, c *Client) error {
	var entry struct {
		Locking float64 `json:"lockingTime"`
		Token   string  `json:"sess_token"`
		Error   string  `json:"loginErrMsg"`
		Refresh bool    `json:"login_need_refresh"`
	}
	type loose struct {
		Locking json.Number `json:"lockingTime"`
		Token   string      `json:"sess_token"`
		Error   string      `json:"loginErrMsg"`
		Refresh any         `json:"login_need_refresh"`
	}
	read := func(r *Response) error {
		var l loose
		if err := json.Unmarshal(r.Body, &l); err != nil {
			return fmt.Errorf("the router's login answered with something unexpected")
		}
		entry.Locking, _ = l.Locking.Float64()
		entry.Token, entry.Error = l.Token, l.Error
		entry.Refresh = l.Refresh == true || l.Refresh == 1.0
		return nil
	}
	r, err := c.Do(ctx, "GET", "/?_type=loginData&_tag=login_entry", nil, nil)
	if err != nil {
		return err
	}
	if err := read(r); err != nil {
		return err
	}
	if entry.Locking != 0 || entry.Token == "" {
		return ErrLocked
	}
	r, err = d.get(ctx, c, "loginData", "login_token")
	if err != nil {
		return err
	}
	var token struct {
		Text string `xml:",chardata"`
	}
	if xml.Unmarshal(r.Body, &token) != nil || strings.TrimSpace(token.Text) == "" {
		return fmt.Errorf("the router's login answered with something unexpected")
	}
	sum := sha256.Sum256([]byte(c.Password + strings.TrimSpace(token.Text)))
	form := url.Values{"action": {"login"}, "Password": {hex.EncodeToString(sum[:])}, "Username": {c.User}, "_sessionTOKEN": {entry.Token}}
	r, err = c.Do(ctx, "POST", "/?_type=loginData&_tag=login_entry", []byte(form.Encode()), map[string]string{"Content-Type": "application/x-www-form-urlencoded"})
	if err != nil {
		return err
	}
	if err := read(r); err != nil {
		return err
	}
	if entry.Locking != 0 {
		return ErrLocked
	}
	if entry.Error != "" {
		return ErrPassword
	}
	_, err = c.Do(ctx, "GET", "/", nil, nil)
	return err
}

type zteInstance struct {
	Names  []string `xml:"ParaName"`
	Values []string `xml:"ParaValue"`
}

func (d *zteDriver) Stations(ctx context.Context, c *Client) ([]Station, error) {
	heard := false
	for i := range zteTables {
		n := (d.table + i) % len(zteTables)
		r, err := d.get(ctx, c, "menuData", zteTables[n].tag)
		if err != nil {
			return nil, err
		}
		if r.Code == 404 {
			continue
		}
		if strings.Contains(string(r.Body), "SessionTimeout") {
			// The router serves the table only after its page was opened.
			if _, err := d.get(ctx, c, "menuView", "localNetStatus"); err != nil {
				return nil, err
			}
			if r, err = d.get(ctx, c, "menuData", zteTables[n].tag); err != nil {
				return nil, err
			}
			if strings.Contains(string(r.Body), "SessionTimeout") {
				return nil, errSession
			}
		}
		list, known := zteStations(r.Body, zteTables[n].node)
		heard = heard || known
		if len(list) > 0 {
			d.table = n
			return list, nil
		}
	}
	if !heard {
		return nil, errSession
	}
	return nil, nil
}

// zteStations reads the device table. known is false when it is not a table.
func zteStations(body []byte, node string) (list []Station, known bool) {
	dec := xml.NewDecoder(strings.NewReader(string(body)))
	inside := false
	for {
		t, err := dec.Token()
		if err != nil {
			return list, known
		}
		switch t := t.(type) {
		case xml.StartElement:
			switch {
			case t.Name.Local == "ajax_response_xml_root":
				known = true
			case t.Name.Local == node:
				inside = true
			case inside && t.Name.Local == "Instance":
				var in zteInstance
				if dec.DecodeElement(&in, &t) != nil {
					continue
				}
				v := map[string]string{}
				for i := range min(len(in.Names), len(in.Values)) {
					v[strings.TrimSpace(in.Names[i])] = strings.TrimSpace(in.Values[i])
				}
				list = append(list, Station{ID: first(v["MACAddress"], v["MACAddr"]), Name: first(v["AliasName2"], v["HostName"]), IP: v["IPAddress"], RSSI: dbm(first(v["RSSI"], v["Rssi"]))})
			}
		case xml.EndElement:
			if t.Name.Local == node {
				inside = false
			}
		}
	}
}
