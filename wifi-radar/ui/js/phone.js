// The "Open on phone" window on the computer.

const $ = (id) => document.getElementById(id);

export class PhoneWindow {
  constructor(live) {
    this.live = live; this.box = $('phone'); this.state = null;
    live.onphone = (s) => { this.state = s; if (this.box.open) this.#show(); };
    $('phone-done').onclick = () => this.box.close();
    $('phone-off').onclick = async () => { await this.#switch('DELETE'); this.box.close(); };
    $('phone-copy').onclick = async () => { try { await navigator.clipboard.writeText(this.state.link); $('phone-copy').textContent = 'Copied'; } catch { $('phone-copy').textContent = this.state.link; } };
    this.box.onclick = (e) => { if (e.target === this.box) this.box.close(); };
    $('phone-help').textContent = `Nothing opens on the phone? ${/Win/.test(navigator.platform) ? 'If Windows asked about network access, choose Allow. ' : ''}Guest Wi-Fi keeps phones away from the computer, so use the normal one.`;
  }

  async open() { $('phone-copy').textContent = 'Copy the link'; this.error = ''; this.box.showModal(); this.#show(); if (!this.state?.on) await this.#switch('POST'); }

  async #switch(method) { try { await this.live.call(method, '/api/phone'); } catch (e) { this.error = e.message; this.#show(); } }

  #show() {
    const s = this.state || {}, n = s.watching || 0, ready = s.on && s.code;
    const svg = $('phone-code'); svg.style.visibility = ready ? '' : 'hidden';
    if (ready && svg.dataset.link !== s.link) {
      svg.dataset.link = s.link; svg.setAttribute('viewBox', `-4 -4 ${s.size + 8} ${s.size + 8}`); svg.querySelector('path').setAttribute('d', s.code);
    }
    const say = $('phone-state'), text = this.error || s.message || (!ready ? 'Opening…' : n ? `${n} ${n === 1 ? 'phone is' : 'phones are'} watching` : 'Waiting for a phone');
    if (say.textContent !== text) say.textContent = text;
    say.dataset.state = this.error || s.message ? 'bad' : n ? 'good' : 'wait';
    $('phone-copy').disabled = !ready;
  }
}
