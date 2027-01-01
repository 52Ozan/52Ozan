package app

import (
	"bufio"
	"encoding/binary"
	"encoding/hex"
	"net"
	"os"
	"strings"
)

// gateway returns the address of the home router.
func gateway() string {
	f, err := os.Open("/proc/net/route")
	if err != nil {
		return ""
	}
	defer f.Close()
	for s := bufio.NewScanner(f); s.Scan(); {
		p := strings.Fields(s.Text())
		if len(p) < 4 || p[1] != "00000000" || p[2] == "00000000" {
			continue
		}
		if b, err := hex.DecodeString(p[2]); err == nil && len(b) == 4 {
			ip := make(net.IP, 4)
			binary.BigEndian.PutUint32(ip, binary.LittleEndian.Uint32(b))
			return ip.String()
		}
	}
	return ""
}
