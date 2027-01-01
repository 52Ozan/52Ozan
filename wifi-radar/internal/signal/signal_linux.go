package signal

import (
	"bufio"
	"os"
	"strconv"
	"strings"

	"github.com/mdlayher/wifi"
)

type linuxReader struct{ client *wifi.Client }

// Open asks the kernel (nl80211) and falls back to /proc/net/wireless.
func Open() (Reader, error) {
	c, err := wifi.New()
	if err != nil {
		if _, perr := fromProc(); perr == nil {
			return &linuxReader{}, nil
		}
		return nil, ErrNoWifi
	}
	return &linuxReader{client: c}, nil
}

func (r *linuxReader) Read() (int, error) {
	if r.client != nil {
		if ifis, err := r.client.Interfaces(); err == nil {
			for _, ifi := range ifis {
				if ifi.Type != wifi.InterfaceTypeStation {
					continue
				}
				infos, err := r.client.StationInfo(ifi)
				if err != nil {
					continue
				}
				for _, s := range infos {
					if plausible(s.Signal) {
						return s.Signal, nil
					}
				}
			}
		}
	}
	return fromProc()
}

func (r *linuxReader) Close() {
	if r.client != nil {
		r.client.Close()
	}
}

func fromProc() (int, error) {
	f, err := os.Open("/proc/net/wireless")
	if err != nil {
		return 0, ErrNoWifi
	}
	defer f.Close()
	for s := bufio.NewScanner(f); s.Scan(); {
		if v, ok := parseProcLine(s.Text()); ok {
			return v, nil
		}
	}
	return 0, ErrNoWifi
}

// parseProcLine reads a line such as "wlan0: 0000   58.  -52.  -256 ...".
func parseProcLine(line string) (int, bool) {
	name, rest, ok := strings.Cut(line, ":")
	fields := strings.Fields(rest)
	if !ok || strings.Contains(name, "|") || len(fields) < 3 {
		return 0, false
	}
	v, err := strconv.ParseFloat(strings.TrimSuffix(fields[2], "."), 64)
	if err != nil || !plausible(int(v)) {
		return 0, false
	}
	return int(v), true
}
