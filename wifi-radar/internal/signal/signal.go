// Package signal reads how strongly this computer hears its Wi-Fi router.
package signal

import "errors"

// ErrNoWifi means that this computer is not connected over Wi-Fi.
var ErrNoWifi = errors.New("this computer is not on Wi-Fi")

// Reader returns the current signal strength in dBm (about -30 near the
// router, about -80 far away).
type Reader interface {
	Read() (int, error)
	Close()
}

// plausible keeps driver placeholders such as 0 or -127 out.
func plausible(dbm int) bool { return dbm < 0 && dbm > -110 }
