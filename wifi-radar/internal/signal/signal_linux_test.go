package signal

import "testing"

func TestProcLine(t *testing.T) {
	for line, want := range map[string]int{
		"wlan0: 0000   58.  -52.  -256        0      0      0      0      0        0": -52,
		"wlp3s0: 0000   70.  -40.  -256       0      0      0      0      0        0": -40,
		"Inter-| sta-|   Quality        |   Discarded packets":                        0,
		" face | tus | link level noise |  nwid  crypt   frag":                        0,
		"wlan0: 0000    0.  -256.  -256 0 0 0 0 0 0":                                  0,
	} {
		if got, ok := parseProcLine(line); got != want || ok != (want != 0) {
			t.Errorf("%q: got %d %v, want %d", line, got, ok, want)
		}
	}
}
