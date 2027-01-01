// Readings from the local program, as a stream of JSON lines.

const RETRY_MS = 2000;

export class LiveSource {
  kind = 'live';
  constructor(key) { this.key = key; this.queue = []; this.offset = null; this.state = null; this.up = false; this.heardAt = 0; }

  async call(method, path, body) {
    const r = await fetch(path, { method, headers: { 'X-Radar-Key': this.key, ...(body && { 'Content-Type': 'application/json' }) }, body: body && JSON.stringify(body) });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || `The program answered with error ${r.status}.`);
    return data;
  }

  /** Loads the saved home and starts listening. */
  async open() {
    const home = await this.call('GET', '/api/home');
    this.queue = [];
    this.stop?.abort(); this.stop = new AbortController(); this.#listen(this.stop);
    return { ...home, doors: home.doors?.length || home.rooms.length ? home.doors : [] };
  }
  pause() { this.stop?.abort(); this.up = false; }
  saveHome(home) { return this.call('PUT', '/api/home', home); }
  connectRouter(form) { return this.call('POST', '/api/router', form); }
  forgetRouter() { return this.call('DELETE', '/api/router'); }

  async #listen(stop) {
    while (!stop.signal.aborted) {
      try {
        const r = await fetch('/api/stream', { headers: { 'X-Radar-Key': this.key }, signal: stop.signal });
        // A restarted program has a new key, which only a new page can know.
        if (r.status === 403) { location.reload(); return; }
        const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
        let rest = '';
        for (;;) {
          const { value, done } = await reader.read(); if (done) break;
          const lines = (rest + value).split('\n'); rest = lines.pop();
          for (const line of lines) if (line) this.#line(JSON.parse(line));
        }
      } catch { /* the program was closed: keep trying */ }
      this.up = false;
      if (!stop.signal.aborted) await new Promise((ok) => setTimeout(ok, RETRY_MS));
    }
  }

  #line(msg) {
    const gap = msg.now - performance.now();
    this.offset = this.offset === null || Math.abs(gap - this.offset) > 2000 ? gap : Math.max(this.offset, gap);
    this.up = true; this.heardAt = performance.now();
    for (const [t, id, rssi] of msg.r || []) this.queue.push({ t, id, rssi });
    if (msg.status) { this.state = msg.status; this.onstatus?.(msg.status); }
  }

  take() {
    if (this.offset === null) return [];
    const readings = this.queue.sort((a, b) => a.t - b.t); this.queue = [];
    return [{ now: performance.now() + this.offset, readings }];
  }

  /** Devices the router reports, this computer first. */
  stations() {
    const s = this.state; if (!s) return [];
    const list = (s.stations || []).map((o) => ({ ...o, name: o.name || `Unnamed (${o.id.slice(-5)})` }));
    return s.self.ok ? [{ id: 'self', name: 'This computer', rssi: s.self.rssi }, ...list] : list;
  }

  status() {
    if (!this.up || performance.now() - this.heardAt > 5000) return { ok: false, message: 'Wi-Fi Radar is not running on this computer. Start it again and this page reconnects by itself.' };
    const r = this.state?.router;
    if (r && ['retry', 'password', 'error'].includes(r.state)) return { ok: true, message: r.message };
    return { ok: true, router: r?.state };
  }
}
