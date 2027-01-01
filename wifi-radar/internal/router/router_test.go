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
	if n := hits.Load(); n > 4 {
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

func TestZTE(t *testing.T) {
	for _, old := range []bool{false, true} {
		opened := false
		tryRouter(t, zte, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			c, err := r.Cookie("SID")
			in := err == nil && c.Value == "ok"
			switch tag := r.URL.Query().Get("_tag"); {
			case tag == "login_entry" && r.Method == "GET":
				reply(w, map[string]any{"lockingTime": 0, "sess_token": "st", "loginErrMsg": ""})
			case tag == "login_token":
				_, _ = io.WriteString(w, "<ajax_response_xml_root>12345678</ajax_response_xml_root>")
			case tag == "login_entry":
				_ = r.ParseForm()
				sum := sha256.Sum256([]byte(good + "12345678"))
				if r.PostForm.Get("Password") != hex.EncodeToString(sum[:]) || r.PostForm.Get("_sessionTOKEN") != "st" {
					reply(w, map[string]any{"lockingTime": 0, "loginErrMsg": "User information is wrong, please input the username and password again."})
					return
				}
				http.SetCookie(w, &http.Cookie{Name: "SID", Value: "ok"})
				reply(w, map[string]any{"lockingTime": 0, "loginErrMsg": "", "login_need_refresh": 1})
			case tag == "localNetStatus":
				opened = true
			case r.URL.Path == "/" && tag == "":
			case old && tag == "wlan_client_stat_lua.lua":
				w.WriteHeader(404)
			case !in || !opened:
				_, _ = io.WriteString(w, "<ajax_response_xml_root><IF_ERRORSTR>SessionTimeout</IF_ERRORSTR></ajax_response_xml_root>")
			default:
				node := "OBJ_WLAN_AD_ID"
				if old {
					node = "OBJ_ACCESSDEV_ID"
				}
				_, _ = io.WriteString(w, `<ajax_response_xml_root><IF_ERRORSTR>SUCC</IF_ERRORSTR><`+node+`><Instance><ParaName>HostName</ParaName><ParaValue>TV</ParaValue><ParaName>RSSI</ParaName><ParaValue>-57</ParaValue><ParaName>IPAddress</ParaName><ParaValue>192.168.1.20</ParaValue><ParaName>MACAddress</ParaName><ParaValue>aa:bb:cc:dd:ee:01</ParaValue></Instance></`+node+`></ajax_response_xml_root>`)
			}
		}), nil)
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
