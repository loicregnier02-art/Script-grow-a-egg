// Commandes tactiles (mobile / tablette) : joystick virtuel analogique, caméra au doigt,
// boutons d'action contextuels (à pied / en voiture), écrans tactiles pour dialogues et QTE.
export const IS_TOUCH = (typeof window !== 'undefined') && (('ontouchstart' in window) || (navigator.maxTouchPoints > 0 && matchMedia('(pointer: coarse)').matches));

export class TouchControls {
  constructor(G) {
    this.G = G; const I = G.input;
    I.noLock = true; I.joy = { x: 0, y: 0, active: false };
    document.body.classList.add('touch');
    const root = this.root = document.createElement('div'); root.id = 'touch';
    root.innerHTML = `
      <div id="t-look"></div>
      <div id="t-stick"><div id="t-knob"></div></div>
      <div id="t-btns">
        <button data-k="mouse0" data-hold class="big atk" aria-label="Frapper">👊<small>Frapper</small></button>
        <button data-k="mouse2" class="mid heavy" aria-label="Frappe lourde">💥<small>Lourd</small></button>
        <button data-k="Space" data-hold class="mid jump" aria-label="Sauter">⤒<small>Saut</small></button>
        <button data-k="KeyR" class="sm stand foot" aria-label="Écho">✦<small>Écho</small></button>
        <button data-k="KeyG" class="sm gold foot" aria-label="Heure Dorée">◷<small>Heure</small></button>
        <button data-k="KeyB" class="sm rew foot" aria-label="Rembobiner">↺<small>Rembob.</small></button>
        <button data-k="KeyV" class="sm pose foot" aria-label="Pose">★<small>Pose</small></button>
        <button data-k="ShiftLeft" data-toggle class="sm run foot" aria-label="Sprint">»<small>Sprint</small></button>
        <button data-k="KeyC" class="sm crouch foot" aria-label="Accroupi">⇣<small>Accroupi</small></button>
        <button data-k="KeyH" class="sm horn car" aria-label="Klaxon">📯<small>Klaxon</small></button>
      </div>
      <button id="t-use" data-k="KeyE" aria-label="Interagir">E</button>
      <button id="t-car" data-k="KeyF" aria-label="Véhicule">🚗<small>Voiture</small></button>
      <div id="t-top"><button data-k="KeyM" aria-label="Carte">🗺</button><button data-k="Escape" aria-label="Pause">⏸</button></div>`;
    document.body.appendChild(root);
    // boutons
    for (const b of root.querySelectorAll('button[data-k]')) {
      const k = b.dataset.k; const hold = 'hold' in b.dataset; const toggle = 'toggle' in b.dataset;
      const press = (on) => {
        if (k.startsWith('mouse')) { const n = +k[5]; if (on) { I.mouse[n] = true; I.mPressed[n] = true; } else I.mouse[n] = false; return; }
        if (on) { if (!I.down.has(k)) I.pressed.add(k); I.down.add(k); } else I.down.delete(k);
      };
      b.addEventListener('pointerdown', (e) => {
        e.preventDefault(); e.stopPropagation(); G.audio.init(); b.setPointerCapture?.(e.pointerId);
        if (toggle) { const on = !b.classList.contains('on'); b.classList.toggle('on', on); press(on); return; }
        b.classList.add('on'); press(true);
        if (!hold) setTimeout(() => { press(false); b.classList.remove('on'); }, 90);
      });
      const up = (e) => { if (toggle || !hold) return; b.classList.remove('on'); press(false); };
      b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up); b.addEventListener('lostpointercapture', up);
    }
    // joystick
    const stick = root.querySelector('#t-stick'), knob = root.querySelector('#t-knob');
    let sid = null, cx = 0, cy = 0;
    stick.addEventListener('pointerdown', (e) => { e.preventDefault(); sid = e.pointerId; stick.setPointerCapture(e.pointerId); const r = stick.getBoundingClientRect(); cx = r.left + r.width / 2; cy = r.top + r.height / 2; this.moveStick(e.clientX - cx, e.clientY - cy, knob, r.width / 2); });
    stick.addEventListener('pointermove', (e) => { if (e.pointerId === sid) this.moveStick(e.clientX - cx, e.clientY - cy, knob, stick.clientWidth / 2); });
    const end = (e) => { if (e.pointerId !== sid) return; sid = null; I.joy.x = I.joy.y = 0; I.joy.active = false; knob.style.transform = ''; };
    stick.addEventListener('pointerup', end); stick.addEventListener('pointercancel', end); stick.addEventListener('lostpointercapture', end);
    // caméra : glisser n'importe où sur la zone libre
    const look = root.querySelector('#t-look'); let lid = null, lx = 0, ly = 0;
    look.addEventListener('pointerdown', (e) => { lid = e.pointerId; look.setPointerCapture(e.pointerId); lx = e.clientX; ly = e.clientY; G.audio.init(); });
    look.addEventListener('pointermove', (e) => { if (e.pointerId !== lid) return; const k = 2.6 * (G.settings.touchSens ?? 2) * (844 / Math.max(480, innerWidth)); I.mdx += (e.clientX - lx) * k; I.mdy += (e.clientY - ly) * k * 0.8; lx = e.clientX; ly = e.clientY; });
    const lend = (e) => { if (e.pointerId === lid) lid = null; };
    look.addEventListener('pointerup', lend); look.addEventListener('pointercancel', lend);
    // dialogues : toucher la boîte pour avancer
    document.getElementById('dialogue').addEventListener('pointerdown', (e) => { if (!e.target.closest('.choice')) G.hud.advance(); });
    document.getElementById('card').addEventListener('pointerdown', () => { if (G.qteKey) I.pressed.add(G.qteKey); });
    document.getElementById('bigmap').addEventListener('pointerdown', (e) => { if (e.target.id !== 'bigmap-canvas') I.pressed.add('KeyM'); });
  }
  moveStick(dx, dy, knob, R) {
    const I = this.G.input; const d = Math.hypot(dx, dy); const k = d > R ? R / d : 1;
    dx *= k; dy *= k; knob.style.transform = `translate(${dx}px, ${dy}px)`;
    const nx = dx / R, ny = -dy / R; const m = Math.hypot(nx, ny);
    if (m < 0.15) { I.joy.x = I.joy.y = 0; I.joy.active = false; return; }
    I.joy.x = nx; I.joy.y = ny; I.joy.active = true;
    // pousser le joystick à fond = sprint automatique
    I.joy.sprint = m > 0.95;
  }
  update() {
    const G = this.G; const P = G.player; const r = this.root;
    r.classList.toggle('driving', !!P.vehicle);
    r.classList.toggle('can-use', !!P.interactHint);
    const nearCar = P.vehicle || G.vehicles.list.some((v) => !v.dead && !v.locked && v.pos.distanceTo(P.pos) < 4.2);
    r.classList.toggle('can-car', !!nearCar);
    r.classList.toggle('stand-on', !!G.flags.standAwakened);
  }
}
