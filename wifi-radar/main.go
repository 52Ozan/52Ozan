// Wi-Fi Radar shows movement at home in a 3D view, using only Wi-Fi signals.
package main

import (
	"context"
	"embed"
	"errors"
	"flag"
	"fmt"
	"io"
	"io/fs"
	"net"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"runtime"
	"strconv"
	"syscall"
	"time"

	"github.com/52Ozan/52Ozan/wifi-radar/internal/app"
)

//go:embed ui
var files embed.FS

func main() {
	port := flag.Int("port", 8737, "port for the view on this computer")
	quiet := flag.Bool("no-browser", false, "do not open the browser")
	dir := flag.String("data", "", "folder for the home plan (default: your settings folder)")
	phoneAt := flag.String("phone-at", "", "this computer's address for phones (default: found by itself)")
	flag.Parse()
	if err := run(*port, *quiet, *dir, *phoneAt); err != nil {
		fmt.Fprintln(os.Stderr, "Wi-Fi Radar could not start:", err)
		if runtime.GOOS == "windows" {
			fmt.Fprintln(os.Stderr, "Press Enter to close this window.")
			_, _ = fmt.Scanln()
		}
		os.Exit(1)
	}
}

func run(port int, quiet bool, dir, phoneAt string) error {
	if dir == "" {
		base, err := os.UserConfigDir()
		if err != nil {
			return err
		}
		dir = filepath.Join(base, "Wi-Fi Radar")
	}
	ln, running, err := listen(port)
	if err != nil {
		return err
	}
	if running != "" {
		fmt.Println("Wi-Fi Radar is already running:", running)
		if !quiet {
			browse(running)
		}
		return nil
	}
	store, err := app.OpenStore(dir)
	if err != nil {
		return err
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM, syscall.SIGHUP) // also when the window is closed
	defer stop()
	ui, _ := fs.Sub(files, "ui")
	a := app.New(store)
	go a.Run(ctx)
	go (&app.Phone{App: a, UI: ui, Port: port + 10, At: phoneAt}).Run(ctx)
	_, p, _ := net.SplitHostPort(ln.Addr().String())
	srv := &http.Server{Handler: (&app.Server{App: a, UI: ui, Port: p}).Handler(ctx), ReadHeaderTimeout: 5 * time.Second}
	link := "http://127.0.0.1:" + p
	fmt.Printf("\n  Wi-Fi Radar is running.\n\n  Open %s in your browser.\n  Keep this window open. Close it to stop.\n\n", link)
	if !quiet {
		browse(link)
	}
	go func() {
		<-ctx.Done()
		done, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = srv.Shutdown(done)
	}()
	err = srv.Serve(ln)
	a.Disconnect()
	if !errors.Is(err, http.ErrServerClosed) {
		return err
	}
	return nil
}

// listen takes the port, or the next free one. If Wi-Fi Radar already runs
// there, it returns its link.
func listen(port int) (net.Listener, string, error) {
	var last error
	for p := port; p < port+20; p++ {
		addr := net.JoinHostPort("127.0.0.1", strconv.Itoa(p))
		ln, err := net.Listen("tcp", addr)
		if err == nil {
			return ln, "", nil
		}
		last = err
		c := http.Client{Timeout: time.Second}
		if r, err := c.Get("http://" + addr + "/hello"); err == nil {
			b, _ := io.ReadAll(io.LimitReader(r.Body, 64))
			r.Body.Close()
			if string(b) == "wifi-radar" {
				return nil, "http://" + addr, nil
			}
		}
	}
	return nil, "", last
}

func browse(link string) {
	cmd := exec.Command("xdg-open", link)
	switch runtime.GOOS {
	case "windows":
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", link)
	case "darwin":
		cmd = exec.Command("/usr/bin/open", link)
	}
	if cmd.Start() == nil {
		go func() { _ = cmd.Wait() }()
	}
}
