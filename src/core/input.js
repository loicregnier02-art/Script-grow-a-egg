// Gestion clavier/souris. On utilise e.code (position physique) : ZQSD sur AZERTY = WASD sur QWERTY.
export class Input {
  constructor(canvas) {
    this.canvas = canvas;
    this.down = new Set(); this.pressed = new Set(); this.released = new Set();
    this.mdx = 0; this.mdy = 0; this.wheel = 0;
    this.mouse = [false, false, false]; this.mPressed = [false, false, false];
    this.locked = false; this.layout = null; this.enabled = true;
    addEventListener('keydown', (e) => {
      if (e.code === 'Tab' || e.code === 'Space' || e.code.startsWith('Arrow')) e.preventDefault();
      if (!this.down.has(e.code)) this.pressed.add(e.code);
      this.down.add(e.code);
    });
    addEventListener('keyup', (e) => { this.down.delete(e.code); this.released.add(e.code); });
    addEventListener('blur', () => { this.down.clear(); this.mouse = [false, false, false]; });
    addEventListener('mousemove', (e) => { if (this.locked || (this.noLock && this.inside)) { this.mdx += e.movementX; this.mdy += e.movementY; } });
    canvas.addEventListener('mouseenter', () => { this.inside = true; }); canvas.addEventListener('mouseleave', () => { this.inside = false; });
    canvas.addEventListener('mousedown', (e) => { this.mouse[e.button] = true; this.mPressed[e.button] = true; });
    addEventListener('mouseup', (e) => { this.mouse[e.button] = false; });
    addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('wheel', (e) => { this.wheel += Math.sign(e.deltaY); }, { passive: true });
    document.addEventListener('pointerlockchange', () => { this.locked = document.pointerLockElement === canvas; });
    document.addEventListener('pointerlockerror', () => { this.noLock = true; });
    if (navigator.keyboard && navigator.keyboard.getLayoutMap) {
      navigator.keyboard.getLayoutMap().then((m) => { this.layout = m; }).catch(() => {});
    }
  }
  lock() { if (this.noLock || this.locked || !this.canvas.requestPointerLock) return; try { const p = this.canvas.requestPointerLock(); if (p && p.catch) p.catch(() => { this.lockFails = (this.lockFails || 0) + 1; if (this.lockFails > 1) this.noLock = true; }); } catch (e) { this.noLock = true; } }
  unlock() { if (document.pointerLockElement) document.exitPointerLock(); }
  key(c) { return this.enabled && this.down.has(c); }
  hit(c) { return this.enabled && this.pressed.has(c); }
  click(b = 0) { return this.enabled && this.mPressed[b]; }
  held(b = 0) { return this.enabled && this.mouse[b]; }
  axis(neg, pos) { return (this.key(pos) ? 1 : 0) - (this.key(neg) ? 1 : 0); }
  label(code) {
    if (this.layout && this.layout.get(code)) return this.layout.get(code).toUpperCase();
    const map = { Space: 'ESPACE', ShiftLeft: 'MAJ', ControlLeft: 'CTRL', Escape: 'ÉCHAP', Tab: 'TAB', Enter: 'ENTRÉE' };
    if (map[code]) return map[code];
    return code.replace('Key', '').replace('Digit', '');
  }
  endFrame() { this.pressed.clear(); this.released.clear(); this.mdx = 0; this.mdy = 0; this.wheel = 0; this.mPressed = [false, false, false]; }
}
