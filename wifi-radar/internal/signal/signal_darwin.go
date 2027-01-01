package signal

import (
	"bufio"
	"io"
	"os/exec"
	"strconv"
	"strings"
	"sync"
	"time"
)

// macOS gives the signal strength to its built-in scripting host without any
// permission prompt. One script keeps running and prints a number ten times a
// second; 0 means that the Mac is not connected.
const script = `
ObjC.import('CoreWLAN'); ObjC.import('Foundation');
const out = $.NSFileHandle.fileHandleWithStandardOutput;
const wifi = $.CWWiFiClient.sharedWiFiClient;
while (true) {
  let v = 0;
  try { v = Number(wifi.interface.rssiValue) || 0; } catch (e) {}
  out.writeData($(String(v) + '\n').dataUsingEncoding($.NSUTF8StringEncoding));
  $.NSThread.sleepForTimeInterval(0.1);
}`

type macReader struct {
	cmd  *exec.Cmd
	mu   sync.Mutex
	last int
	at   time.Time
}

func Open() (Reader, error) {
	cmd := exec.Command("/usr/bin/osascript", "-l", "JavaScript", "-e", script)
	// A closed input makes the script end together with this program.
	out, err := cmd.StdoutPipe()
	if err != nil {
		return nil, err
	}
	if err := cmd.Start(); err != nil {
		return nil, err
	}
	r := &macReader{cmd: cmd}
	go r.follow(out)
	return r, nil
}

func (r *macReader) follow(out io.Reader) {
	for s := bufio.NewScanner(out); s.Scan(); {
		v, err := strconv.Atoi(strings.TrimSpace(s.Text()))
		if err != nil {
			continue
		}
		r.mu.Lock()
		r.last, r.at = v, time.Now()
		r.mu.Unlock()
	}
	_ = r.cmd.Wait()
}

func (r *macReader) Read() (int, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if time.Since(r.at) > 3*time.Second || !plausible(r.last) {
		return 0, ErrNoWifi
	}
	return r.last, nil
}

func (r *macReader) Close() {
	if r.cmd.Process != nil {
		_ = r.cmd.Process.Kill()
	}
}
