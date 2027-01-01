package app

import (
	"net"
	"sync"
	"time"
)

// newPinger returns a function that sends one tiny packet to a device. Every
// packet makes the device answer on the air, whether or not a program listens.
// Each device gets its own outgoing connection: an open port would make
// Windows ask about the firewall.
func newPinger() func(ip string) {
	var mu sync.Mutex
	conns := map[string]net.Conn{}
	return func(ip string) {
		mu.Lock()
		defer mu.Unlock()
		c := conns[ip]
		if c == nil {
			var err error
			if c, err = net.Dial("udp4", net.JoinHostPort(ip, "9")); err != nil { // port 9: discard
				return
			}
			conns[ip] = c
		}
		_ = c.SetWriteDeadline(time.Now().Add(50 * time.Millisecond))
		// An error only repeats that nobody listens there, which is expected.
		_, _ = c.Write([]byte{0})
	}
}
