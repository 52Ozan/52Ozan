// Readings from the local program, as a stream of JSON lines.

const RETRY_MS = 2000;

export class LiveSource {
  kind = 'live';
  /** @param phone this page only watches, from a phone */
  constructor(key, phone = false) { this.key = key; this.phone = phone; this.lastT = 0; this.queue = []; this.offset = null; this.state = null; this.up = false; this.heardAt = 0; }

  async call(method, path, body) {
    const r = await fetch(path, { method, headers: { 'X-Radar-Key': this.key, ...(body && { 'Content-Type': 'application/json' }) }, body: body && JSON.stringify(body) });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || `The program answered with error ${r.status}.`);
    return data;
  }

  /** Loads the saved home and starts listening. */
  async open() {
    this.queue = []; this.lastT = 0;
    this.stop?.abort(); this.stop = new AbortController();
    try { return await this.#home(); } finally { this.#listen(this.stop); }
  }
  async #home() {
    const home = await this.call('GET', '/api/home'); this.saved = JSON.stringify(home);
    return { ...home, doors: home.doors?.length || home.rooms.length ? home.doors : [] };
  }
  /** The floor plan may have been changed on the computer. */
  async #homeAgain() { const was = this.saved; try { const home = await this.#home(); if (this.saved !== was) this.onhome?.(home); } catch { /* the next connection asks again */ } }
  pause() { this.stop?.abort(); this.up = false; }
  saveHome(home) { return this.call('PUT', '/api/home', home); }
  connectRouter(form) { return this.call('POST', '/api/router', form); }
  forgetRouter() { return this.call('DELETE', '/api/router'); }

  async #listen(stop) {
    while (!stop.signal.aborted) {
      // A phone that slept can keep a dead connection that never reports an error.
      const line = new AbortController(), began = performance.now();
      const watch = setInterval(() => { if (stop.signal.aborted || performance.now() - Math.max(began, this.heardAt) > 6000) line.abort(); }, 1000);
      stop.signal.addEventListener('abort', () => line.abort(), { once: true });
      this.skip = this.lastT; this.homeNo = undefined;
      try {
        const r = await fetch('/api/stream', { headers: { 'X-Radar-Key': this.key }, signal: line.signal });
        if (r.status === 403) {
          // A restarted program has a new key, which only a new page can know. A phone's key ends when the door is closed.
          if (!this.phone) { location.reload(); return; }
          this.denied = true; this.up = false; clearInterval(watch); return;
        }
        const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
        let rest = '';
        for (;;) {
          const { value, done } = await reader.read(); if (done) break;
          const lines = (rest + value).split('\n'); rest = lines.pop();
          for (const line of lines) if (line) this.#line(JSON.parse(line));
        }
      } catch { /* the program was closed: keep trying */ }
      clearInterval(watch); this.up = false;
      if (!stop.signal.aborted) await new Promise((ok) => setTimeout(ok, RETRY_MS));
    }
  }

  #line(msg) {
    const gap = msg.now - performance.now();
    this.offset = this.offset === null || Math.abs(gap - this.offset) > 2000 ? gap : Math.max(this.offset, gap);
    this.up = true; this.heardAt = performance.now();
    // A new connection starts with the last minute and a half again.
    for (const [t, id, rssi] of msg.r || []) if (t > this.skip) { this.queue.push({ t, id, rssi }); this.lastT = Math.max(this.lastT, t); }
    if (msg.status) {
      this.state = msg.status; this.onstatus?.(msg.status); this.onphone?.(msg.status.phone);
      if (this.phone && msg.status.homeNo !== this.homeNo) { this.homeNo = msg.status.homeNo; this.#homeAgain(); }
    }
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
    if (this.denied) return { ok: false, message: 'This link no longer works. Choose “Open on phone” on the computer and scan the new code.' };
    if (!this.up || performance.now() - this.heardAt > 5000) return { ok: false, message: this.phone ? 'The computer does not answer. Is it on, with Wi-Fi Radar open, and is this phone on the home Wi-Fi?' : 'Wi-Fi Radar is not running on this computer. Start it again and this page reconnects by itself.' };
    const r = this.state?.router;
    if (r && ['retry', 'password', 'error'].includes(r.state)) return { ok: true, message: r.message };
    return { ok: true, router: r?.state };
  }
}
