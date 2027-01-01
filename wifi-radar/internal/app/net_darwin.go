package app

import (
	"net"
	"os/exec"
	"strings"
)

// gateway returns the address of the home router.
func gateway() string {
	out, err := exec.Command("/sbin/route", "-n", "get", "default").Output()
	if err != nil {
		return ""
	}
	for line := range strings.Lines(string(out)) {
		if k, v, ok := strings.Cut(strings.TrimSpace(line), ":"); ok && k == "gateway" && net.ParseIP(strings.TrimSpace(v)) != nil {
			return strings.TrimSpace(v)
		}
	}
	return ""
}
