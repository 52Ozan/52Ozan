package router

import (
	"context"
	"crypto/md5"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
)

// Pretend routers answer the way the real ones are documented to. They prove
// that the two sides of each conversation fit, not that a given model works.

const good, tvMAC = "s3cret", "aa:bb:cc:dd:ee:01"

func tryRouter(t *testing.T, kind Kind, h http.Handler, tune func(Driver, *httptest.Server)) {
	t.Helper()
	var hits atomic.Int64
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { hits.Add(1); h.ServeHTTP(w, r) }))
	defer srv.Close()
	if tune != nil {
		make := kind.New
		kind.New = func() Driver { d := make(); tune(d, srv); return d }
	}
	ctx := context.Background()
	s, list, err := Connect(ctx, kind, Login{srv.URL, "admin", good})
	if err != nil {
		t.Fatalf("right password: %v", err)
	}
	if len(list) != 1 || list[0].ID != tvMAC || list[0].Name != "TV" || list[0].IP != "192.168.1.20" || list[0].RSSI > -50 || list[0].RSSI < -60 {
		t.Fatalf("unexpected stations: %+v", list)
	}
	if list, err = s.Stations(ctx); err != nil || len(list) != 1 {
		t.Fatalf("second look: %v %+v", err, list)
	}
	hits.Store(0)
	if _, _, err = Connect(ctx, kind, Login{srv.URL, "admin", "wrong"}); !errors.Is(err, ErrPassword) {
		t.Fatalf("wrong password gave %v", err)
	}
	if n := hits.Load(); n > 6 {
		t.Errorf("a wrong password caused %d requests", n)
	}
}

func reply(w http.ResponseWriter, v any) { _ = json.NewEncoder(w).Encode(v) }

func TestOpenWrt(t *testing.T) {
	expired := false
	tryRouter(t, openwrt, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		var q struct{ Params []any }
		_ = json.NewDecoder(r.Body).Decode(&q)
		res := func(v ...any) { reply(w, map[string]any{"jsonrpc": "2.0", "id": 1, "result": v}) }
		call := fmt.Sprint(q.Params[1], ".", q.Params[2])
		if call != "session.login" && q.Params[0] != "sess" {
			reply(w, map[string]any{"error": map[string]any{"code": -32002}})
			return
		}
		switch call {
		case "session.login":
			if q.Params[3].(map[string]any)["password"] != good {
				res(6)
				return
			}
			res(0, map[string]any{"ubus_rpc_session": "sess"})
		case "iwinfo.devices":
			if !expired { // the first look meets an ended session and must recover
				expired = true
			}
			res(0, map[string]any{"devices": []string{"phy0-ap0"}})
		case "luci-rpc.getHostHints":
			res(0, map[string]any{"AA:BB:CC:DD:EE:01": map[string]any{"ipaddrs": []string{"192.168.1.20"}, "name": "TV.lan"}})
		case "iwinfo.assoclist":
			res(0, map[string]any{"results": []any{map[string]any{"mac": "AA:BB:CC:DD:EE:01", "signal": -55}}})
		}
	}), nil)
}

func asusHandler(radio string) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		b, _ := io.ReadAll(r.Body)
		if r.URL.Path == "/login.cgi" {
			if strings.Contains(string(b), "YWRtaW46czNjcmV0") {
				reply(w, map[string]any{"asus_token": "tok"})
			} else {
				reply(w, map[string]any{"error_status": "3"})
			}
			return
		}
		if c, err := r.Cookie("asus_token"); err != nil || c.Value != "tok" {
			reply(w, map[string]any{"error_status": "2"})
			return
		}
		if strings.Contains(string(b), "wl_sta_list") {
			_, _ = io.WriteString(w, radio)
			return
		}
		reply(w, map[string]any{"get_clientlist": map[string]any{"maclist": []string{"AA:BB:CC:DD:EE:01"}, "AA:BB:CC:DD:EE:01": map[string]any{"name": "TV", "nickName": "", "ip": "192.168.1.20", "rssi": "-57", "isOnline": "1", "isWL": "2"}, "AA:BB:CC:DD:EE:09": map[string]any{"name": "PC", "rssi": "0", "isOnline": "1", "isWL": "0"}}})
	})
}

func TestAsus(t *testing.T) {
	tryRouter(t, asus, asusHandler(`{"wl_sta_list_2g":{"AA:BB:CC:DD:EE:01":["Yes","Yes","-55"]},"wl_sta_list_5g":{}}`), nil)
	tryRouter(t, asus, asusHandler(`{}`), nil) // older firmware without the per-radio list
}

func TestKeenetic(t *testing.T) {
	tryRouter(t, keenetic, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		c, err := r.Cookie("sid")
		in := err == nil && c.Value == "ok"
		switch {
		case r.URL.Path == "/auth" && r.Method == "GET":
			w.Header().Set("X-NDM-Challenge", "chal")
			w.Header().Set("X-NDM-Realm", "Keenetic Air")
			w.WriteHeader(401)
		case r.URL.Path == "/auth":
			var q map[string]string
			_ = json.NewDecoder(r.Body).Decode(&q)
			a := md5.Sum([]byte("admin:Keenetic Air:" + good))
			b := sha256.Sum256([]byte("chal" + hex.EncodeToString(a[:])))
			if q["password"] != hex.EncodeToString(b[:]) {
				w.WriteHeader(401)
				return
			}
			http.SetCookie(w, &http.Cookie{Name: "sid", Value: "ok"})
		case !in:
			w.WriteHeader(401)
		case r.URL.Path == "/rci/show/associations":
			reply(w, map[string]any{"station": []any{map[string]any{"mac": tvMAC, "rssi": -55}}})
		default:
			reply(w, map[string]any{"host": []any{map[string]any{"mac": tvMAC, "ip": "192.168.1.20", "name": "TV"}}})
		}
	}), nil)
}

func TestFritz(t *testing.T) {
	soap := func(w http.ResponseWriter, v map[string]string) {
		out := `<?xml version="1.0"?><s:Envelope xmlns:s="x"><s:Body><u:R xmlns:u="y">`
		for k, x := range v {
			out += "<" + k + ">" + x + "</" + k + ">"
		}
		_, _ = io.WriteString(w, out+`</u:R></s:Body></s:Envelope>`)
	}
	h := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		a := challenge(r.Header.Get("Authorization"))
		sum := func(s string) string { m := md5.Sum([]byte(s)); return hex.EncodeToString(m[:]) }
		want := sum(sum("admin:F!Box SOAP-Auth:"+good) + ":abc:" + a["nc"] + ":" + a["cnonce"] + ":auth:" + sum("POST:"+r.URL.Path))
		if a["response"] != want {
			w.Header().Set("WWW-Authenticate", `Digest realm="F!Box SOAP-Auth", nonce="abc", algorithm=MD5, qop="auth"`)
			w.WriteHeader(401)
			return
		}
		switch _, action, _ := strings.Cut(r.Header.Get("SOAPAction"), "#"); {
		case strings.HasSuffix(r.URL.Path, "3"):
			w.WriteHeader(500)
		case action == "GetTotalAssociations" && strings.HasSuffix(r.URL.Path, "2"):
			soap(w, map[string]string{"NewTotalAssociations": "0"})
		case action == "GetTotalAssociations":
			soap(w, map[string]string{"NewTotalAssociations": "1"})
		case action == "GetGenericAssociatedDeviceInfo":
			soap(w, map[string]string{"NewAssociatedDeviceMACAddress": "AA:BB:CC:DD:EE:01", "NewAssociatedDeviceIPAddress": "192.168.1.20", "NewX_AVM-DE_SignalStrength": "65"})
		case action == "GetHostNumberOfEntries":
			soap(w, map[string]string{"NewHostNumberOfEntries": "1"})
		case action == "GetGenericHostEntry":
			soap(w, map[string]string{"NewMACAddress": "AA:BB:CC:DD:EE:01", "NewIPAddress": "192.168.1.20", "NewHostName": "TV"})
		}
	})
	tryRouter(t, fritz, h, func(d Driver, s *httptest.Server) { d.(*fritzDriver).port = s.URL[strings.LastIndex(s.URL, ":")+1:] })
}

func TestUniFi(t *testing.T) {
	tryRouter(t, unifi, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/auth/login" {
			var q map[string]any
			_ = json.NewDecoder(r.Body).Decode(&q)
			if q["password"] != good {
				w.WriteHeader(403)
				return
			}
			http.SetCookie(w, &http.Cookie{Name: "TOKEN", Value: "ok", Path: "/"})
			return
		}
		if c, err := r.Cookie("TOKEN"); err != nil || c.Value != "ok" {
			w.WriteHeader(401)
			return
		}
		reply(w, map[string]any{"data": []any{map[string]any{"mac": tvMAC, "name": "TV", "ip": "192.168.1.20", "signal": -55}, map[string]any{"mac": "aa:bb:cc:dd:ee:02", "is_wired": true}}})
	}), func(d Driver, s *httptest.Server) {})
}

func TestMikroTik(t *testing.T) {
	tryRouter(t, mikrotik, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if u, p, _ := r.BasicAuth(); u != "admin" || p != good {
			w.WriteHeader(401)
			return
		}
		switch r.URL.Path {
		case "/rest/interface/wireless/registration-table":
			reply(w, []any{map[string]any{"mac-address": "AA:BB:CC:DD:EE:01", "signal-strength": "-55@6Mbps"}})
		case "/rest/ip/dhcp-server/lease":
			reply(w, []any{map[string]any{"mac-address": "AA:BB:CC:DD:EE:01", "host-name": "TV", "active-address": "192.168.1.20"}})
		default:
			w.WriteHeader(400)
		}
	}), nil)
}

// zteBox is a pretend ZTE. A table is served only after its page was opened.
type zteBox struct {
	tables map[string]map[string]string // page -> table -> answer
	busy   bool
	page   string
	in     bool
	outs   int
}

func (b *zteBox) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	kind, tag := r.URL.Query().Get("_type"), r.URL.Query().Get("_tag")
	if a := r.URL.Query().Get("Action"); a != "" {
		tag += "&Action=" + a + "&ParentID=" + r.URL.Query().Get("ParentID")
	}
	c, err := r.Cookie("SID")
	in := b.in && err == nil && c.Value == "ok"
	switch {
	case tag == "login_entry" && r.Method == "GET":
		reply(w, map[string]any{"lockingTime": 0, "sess_token": "st", "loginErrMsg": ""})
	case tag == "login_token":
		_, _ = io.WriteString(w, "<ajax_response_xml_root>12345678</ajax_response_xml_root>")
	case tag == "login_entry":
		_ = r.ParseForm()
		sum := sha256.Sum256([]byte(good + "12345678"))
		switch {
		case r.PostForm.Get("Password") != hex.EncodeToString(sum[:]) || r.PostForm.Get("_sessionTOKEN") != "st":
			reply(w, map[string]any{"lockingTime": 0, "loginErrMsg": "User information is wrong, please input the username and password again."})
		case b.busy:
			reply(w, map[string]any{"lockingTime": 0, "loginErrType": "e_exceed_max_user_preempt", "loginErrMsg": "busy"})
		default:
			b.in = true
			http.SetCookie(w, &http.Cookie{Name: "SID", Value: "ok"})
			reply(w, map[string]any{"lockingTime": 0, "loginErrMsg": "", "login_need_refresh": true})
		}
	case tag == "logout_entry":
		b.in = false
		b.outs++
		reply(w, map[string]any{"need_refresh": true})
	case kind == "menuView":
		b.page = tag
		_, _ = io.WriteString(w, `<script>url="topo_lua.lua&ParentID=" + id + "&Action=GetPopData"; x="&Action=SET_ALIAS"</script>`)
	case kind == "menuData":
		if a, ok := b.tables[b.page][tag]; ok && in {
			_, _ = io.WriteString(w, a)
			return
		}
		_, _ = io.WriteString(w, "<ajax_response_xml_root><IF_ERRORSTR>SessionTimeout</IF_ERRORSTR></ajax_response_xml_root>")
	}
}

func zteList(node string, pairs ...string) string {
	out := "<" + node + "><Instance>"
	for i := 0; i < len(pairs); i += 2 {
		out += "<ParaName>" + pairs[i] + "</ParaName><ParaValue>" + pairs[i+1] + "</ParaValue>"
	}
	return out + "</Instance></" + node + ">"
}

func zteAnswer(lists ...string) string {
	return "<ajax_response_xml_root><IF_ERRORSTR>SUCC</IF_ERRORSTR>" + strings.Join(lists, "") + "</ajax_response_xml_root>"
}

var zteBoxes = map[string]map[string]map[string]string{
	// The field names are those of a real H3600 V9's report.
	"H3600 network map": {"mmTopology": {
		"topo_lua.lua": `{"controllerData":{"instID":"MESH.CONTROLLER"},"agentlay1":{"1":{"MacAddr":"02:00:00:00:00:02","BhStaRssi":0},"MGET_INST_NUM":1},"agentlay2":{"MGET_INST_NUM":0}}`,
		"topo_lua.lua&Action=GetPopData&ParentID=02:00:00:00:00:02": `{"master":{"MacAddr":"02:00:00:00:00:02","Rssi":-20},"lan":{"1":{"MacAddr":"02:00:00:00:00:09","Rssi":-1},"MGET_INST_NUM":1},"wlan2G":{"MGET_INST_NUM":0},"wlan5G":{"1":{"MacAddr":"AA:BB:CC:DD:EE:01","HostName":"TV","IpAddr":"192.168.1.20","Rssi":-55,"SNR":40},"MGET_INST_NUM":1}}`,
	}},
	// The names and signals in two lists, as in a Turkish H168A's report.
	"two lists": {"localNetStatus": {"accessdev_ssiddev_lua.lua": zteAnswer(
		zteList("OBJ_LOCALNETWORK_STATUS_ACCESSDEV_ID", "HostName", "TV", "IPAddress", "192.168.1.20", "Active", "1", "MACAddress", "aa:bb:cc:dd:ee:01"),
		zteList("OBJ_WLANAD_ID", "RSSI", "-55", "RXRate", "65000", "ADMACAddress", "aa:bb:cc:dd:ee:01"))}},
	"one list": {"localNetStatus": {"wlan_client_stat_lua.lua": zteAnswer(
		zteList("OBJ_WLAN_AD_ID", "HostName", "TV", "RSSI", "-57", "IPAddress", "192.168.1.20", "MACAddress", "aa:bb:cc:dd:ee:01"))}},
	"home page": {"homePage": {"wlan_homepage_lua.lua": zteAnswer(
		zteList("OBJ_ACCESSDEV_ID", "HostName", "TV", "RSSI", "-57", "IPAddress", "192.168.1.20", "MACAddress", "aa:bb:cc:dd:ee:01"))}},
}

func TestZTE(t *testing.T) {
	for name, tables := range zteBoxes {
		t.Run(name, func(t *testing.T) { tryRouter(t, zte, &zteBox{tables: tables}, nil) })
	}
}

func TestZTEOnHTTPS(t *testing.T) {
	b := &zteBox{tables: zteBoxes["H3600 network map"]}
	safe := httptest.NewTLSServer(b)
	defer safe.Close()
	forward := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Redirect(w, r, safe.URL+r.URL.String(), http.StatusFound)
	}))
	defer forward.Close()
	for _, at := range []string{safe.URL, forward.URL} {
		at = at[strings.Index(at, "//")+2:] // the way a person writes it: without http or https
		s, list, err := Connect(context.Background(), zte, Login{at, "admin", good})
		if err != nil || len(list) != 1 {
			t.Fatalf("%v %+v", err, list)
		}
		if f := Detect(context.Background(), at); f.Kind != "zte" || f.Address != at || f.User != "admin" {
			t.Errorf("found %+v", f)
		}
		outs := b.outs
		if s.Close(); b.outs != outs+1 {
			t.Error("it did not log out")
		}
	}
}

func TestZTEProblemsAreExplained(t *testing.T) {
	try := func(b *zteBox, pass string) error {
		srv := httptest.NewServer(b)
		defer srv.Close()
		_, _, err := Connect(context.Background(), zte, Login{srv.URL, "admin", pass})
		return err
	}
	if err := try(&zteBox{busy: true}, good); !errors.Is(err, ErrBusy) {
		t.Errorf("busy gave %v", err)
	}
	b := &zteBox{tables: map[string]map[string]string{"localNetStatus": {"accessdev_ssiddev_lua.lua": zteAnswer(zteList("OBJ_ACCESSDEV_ID", "HostName", "My-Phone", "MACAddress", "aa:bb:cc:dd:ee:01"))}}}
	err := try(b, good)
	if !errors.Is(err, ErrNoSignals) || errors.Is(err, ErrPassword) || !strings.Contains(err.Error(), "OBJ_ACCESSDEV_ID(HostName,MACAddress)") || strings.Contains(err.Error(), "My-Phone") {
		t.Errorf("no signals gave %v", err)
	}
	if b.outs != 1 {
		t.Error("it stayed logged in")
	}
	var no *Refused
	if err := try(&zteBox{}, "wrong"); !errors.As(err, &no) || !strings.Contains(no.Said, "password") {
		t.Errorf("a wrong password gave %v", err)
	}
}

func TestOnlyHomeAddresses(t *testing.T) {
	c, err := NewClient(Login{Address: "93.184.216.34"})
	if err == nil {
		_, err = c.Do(context.Background(), "GET", "/", nil, nil)
	}
	if !errors.Is(err, ErrNotHome) {
		t.Fatalf("an internet address gave %v", err)
	}
}
