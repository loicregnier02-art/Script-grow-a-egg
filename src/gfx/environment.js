// Ciel physique, soleil/lune, étoiles, nuages, cycle jour/nuit, météo dynamique (pluie, orage, brouillard).
import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { clamp, lerp, smoothstep, damp, frand } from '../core/util.js';
import { cloudTex } from './textures.js';

const WEATHERS = {
  clear: { clouds: 0.25, rain: 0, fog: 0, wind: 0.3, turb: 2.5, dark: 0 },
  cloudy: { clouds: 0.75, rain: 0, fog: 0.15, wind: 0.5, turb: 8, dark: 0.25 },
  rain: { clouds: 0.95, rain: 0.7, fog: 0.35, wind: 0.7, turb: 12, dark: 0.45 },
  storm: { clouds: 1, rain: 1, fog: 0.45, wind: 1, turb: 16, dark: 0.6 },
  fog: { clouds: 0.5, rain: 0, fog: 1, wind: 0.1, turb: 10, dark: 0.3 },
};
export const WEATHER_NAMES = { clear: 'Ensoleillé', cloudy: 'Nuageux', rain: 'Pluie', storm: 'Orage', fog: 'Brouillard' };

export class Environment {
  constructor(renderer, scene, settings) {
    this.r = renderer; this.scene = scene; this.settings = settings;
    this.hours = 9; this.timeSpeed = 1 / 60; // 1 h de jeu = 60 s
    this.locked = false;
    this.weather = 'clear'; this.w = { ...WEATHERS.clear }; this.weatherTimer = 240;
    this.sky = new Sky(); this.sky.scale.setScalar(4500); scene.add(this.sky);
    const u = this.sky.material.uniforms; u.rayleigh.value = 1.6; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.82;
    this.sunDir = new THREE.Vector3();
    // lumière directionnelle principale (soleil ou lune)
    const sun = this.sun = new THREE.DirectionalLight(0xffffff, 3);
    sun.castShadow = true;
    const sm = [1024, 2048, 2048, 4096][settings.quality];
    sun.shadow.mapSize.set(sm, sm);
    const sc = sun.shadow.camera; sc.left = -95; sc.right = 95; sc.top = 95; sc.bottom = -95; sc.near = 1; sc.far = 700;
    sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.04;
    scene.add(sun, sun.target);
    this.hemi = new THREE.HemisphereLight(0xbfd6ff, 0x6b5a45, 0.9); scene.add(this.hemi);
    this.amb = new THREE.AmbientLight(0x404a66, 0.15); scene.add(this.amb);
    scene.fog = new THREE.Fog(0xbcd0e0, 120, 900);
    // étoiles
    const sg = new THREE.BufferGeometry(); const N = 2500; const sp = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) { const v = new THREE.Vector3().randomDirection(); v.y = Math.abs(v.y) * 0.9 + 0.05; v.normalize().multiplyScalar(3000); sp.set([v.x, v.y, v.z], i * 3); }
    sg.setAttribute('position', new THREE.BufferAttribute(sp, 3));
    this.stars = new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xffffff, size: 2.2, sizeAttenuation: false, transparent: true, opacity: 0, fog: false, depthWrite: false }));
    scene.add(this.stars);
    // lune
    this.moon = new THREE.Mesh(new THREE.SphereGeometry(60, 24, 16), new THREE.MeshBasicMaterial({ color: 0xe8ecff, fog: false }));
    scene.add(this.moon);
    // couche nuageuse
    const ct = cloudTex(); ct.repeat.set(3, 3);
    this.cloudMat = new THREE.MeshBasicMaterial({ map: ct, transparent: true, opacity: 0.5, fog: false, depthWrite: false, color: 0xffffff });
    this.clouds = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000).rotateX(Math.PI / 2), this.cloudMat);
    this.clouds.position.y = 700; this.clouds.renderOrder = -1; scene.add(this.clouds);
    // pluie
    const RN = 6000; const rg = new THREE.BufferGeometry(); const rp = new Float32Array(RN * 6);
    for (let i = 0; i < RN; i++) { const x = frand(-60, 60), y = frand(0, 40), z = frand(-60, 60); rp.set([x, y, z, x + 0.05, y - 0.9, z + 0.02], i * 6); }
    rg.setAttribute('position', new THREE.BufferAttribute(rp, 3));
    this.rain = new THREE.LineSegments(rg, new THREE.LineBasicMaterial({ color: 0xaabbd0, transparent: true, opacity: 0, depthWrite: false }));
    this.rain.frustumCulled = false; scene.add(this.rain);
    this.flash = 0; this.lightningT = 8;
    // environnement réfléchi (PMREM)
    this.pmrem = new THREE.PMREMGenerator(renderer.renderer);
    this.envScene = new THREE.Scene(); this.envSky = new Sky(); this.envSky.scale.setScalar(1000); this.envScene.add(this.envSky);
    this.envT = 999; this.lastEnvHour = -10; this.envRT = null;
    // le ciel physique est très lumineux : on le module pour s'accorder à l'exposition de la scène
    for (const sk of [this.sky, this.envSky]) {
      sk.material.uniforms.uGain = { value: 0.5 };
      sk.material.fragmentShader = sk.material.fragmentShader.replace('void main()', 'uniform float uGain;\nvoid main()').replace('gl_FragColor = vec4( retColor, 1.0 );', 'gl_FragColor = vec4( retColor * uGain, 1.0 );');
      sk.material.needsUpdate = true;
    }
    this.wet = 0; this.onThunder = null;
    this.nightFactor = 0;
  }
  setWeather(name, instant = false) { this.weather = name; if (instant) Object.assign(this.w, WEATHERS[name]); this.lastEnvHour = -10; }
  setTime(h) { this.hours = ((h % 24) + 24) % 24; this.lastEnvHour = -10; }
  update(dt, camPos, focus) {
    if (!this.locked) this.hours = (this.hours + dt * this.timeSpeed) % 24;
    // météo aléatoire
    if (!this.locked) { this.weatherTimer -= dt; if (this.weatherTimer < 0) { this.weatherTimer = frand(180, 400); const r = Math.random(); this.weather = r < 0.45 ? 'clear' : r < 0.7 ? 'cloudy' : r < 0.85 ? 'rain' : r < 0.93 ? 'storm' : 'fog'; } }
    const target = WEATHERS[this.weather];
    for (const k in target) this.w[k] = damp(this.w[k], target[k], 0.25, dt);
    const w = this.w;
    // position du soleil : lever 6h, coucher 20h
    const t = (this.hours - 6) / 14; // 0..1 de jour
    const elev = Math.sin(t * Math.PI) * 62 - (t < 0 || t > 1 ? 20 : 0);
    const az = lerp(100, 260, clamp(t, 0, 1));
    const phi = THREE.MathUtils.degToRad(90 - elev), theta = THREE.MathUtils.degToRad(az);
    this.sunDir.setFromSphericalCoords(1, phi, theta);
    const day = smoothstep(-6, 8, elev); const night = 1 - smoothstep(-10, 2, elev);
    this.nightFactor = night; this.dayFactor = day;
    const golden = smoothstep(22, 2, elev) * smoothstep(-6, 3, elev);
    const u = this.sky.material.uniforms;
    u.sunPosition.value.copy(this.sunDir); u.turbidity.value = w.turb; u.rayleigh.value = lerp(1.6, 0.6, w.clouds * 0.6) + golden * 1.2;
    // soleil / lune
    const moonDir = this.sunDir.clone().negate(); moonDir.y = Math.abs(moonDir.y) * 0.8 + 0.25; moonDir.normalize();
    this.moon.position.copy(camPos).addScaledVector(moonDir, 2600); this.moon.visible = night > 0.05;
    const useMoon = elev < -2;
    const ldir = useMoon ? moonDir : this.sunDir;
    const sunCol = new THREE.Color().setHSL(lerp(0.09, 0.12, smoothstep(0, 30, elev)), lerp(0.9, 0.25, smoothstep(5, 40, elev)), lerp(0.55, 0.92, smoothstep(0, 35, elev)));
    if (useMoon) sunCol.setRGB(0.55, 0.65, 1.0);
    this.sun.color.copy(sunCol);
    this.sun.intensity = (useMoon ? 0.3 * night : 2.4 * day) * (1 - w.dark * 0.75);
    // l'ombre suit le point d'intérêt (joueur), alignée sur les texels pour éviter le scintillement
    const f = focus || camPos; const texel = 190 / this.sun.shadow.mapSize.x;
    const fx = Math.round(f.x / texel) * texel, fz = Math.round(f.z / texel) * texel;
    this.sun.target.position.set(fx, f.y, fz);
    this.sun.position.set(fx + ldir.x * 300, f.y + Math.max(0.15, ldir.y) * 300, fz + ldir.z * 300);
    // hémisphère / ambiance
    const skyCol = new THREE.Color(0x9cc4ff).lerp(new THREE.Color(0xffb27a), golden * 0.6).lerp(new THREE.Color(0x1a2446), night).lerp(new THREE.Color(0x8a929c), w.dark * 0.7);
    this.hemi.color.copy(skyCol); this.hemi.groundColor.set(0x5a4a3a).lerp(new THREE.Color(0x0c0c14), night);
    this.hemi.intensity = lerp(0.18, 0.55, day) * (1 - w.dark * 0.3);
    this.amb.intensity = 0.1 + night * 0.25;
    // brouillard couleur horizon
    const fogCol = new THREE.Color(0x93abc4).lerp(new THREE.Color(0xf2b088), golden * 0.7).lerp(new THREE.Color(0x0b1020), night * 0.95).lerp(new THREE.Color(0x8d959e), w.dark * 0.6 * (1 - night));
    this.scene.fog.color.copy(fogCol);
    const dd = this.r.drawDistance || 900;
    this.scene.fog.near = lerp(260, 15, w.fog); this.scene.fog.far = lerp(dd * 1.9, 160, w.fog) * lerp(1, 0.7, w.rain);
    this.r.renderer.toneMappingExposure = lerp(0.82, 0.7, night) * lerp(1, 0.9, w.dark) + golden * 0.08;
    this.stars.material.opacity = night * (1 - w.clouds * 0.9); this.stars.position.copy(camPos);
    this.sky.position.copy(camPos);
    // nuages
    this.cloudMat.opacity = 0.15 + w.clouds * 0.8;
    this.cloudMat.color.copy(new THREE.Color(1, 1, 1).lerp(new THREE.Color(1, 0.72, 0.55), golden).lerp(new THREE.Color(0.12, 0.13, 0.18), night).lerp(new THREE.Color(0.45, 0.47, 0.5), w.dark * (1 - night)));
    this.cloudMat.map.offset.x += dt * 0.0015 * (0.3 + w.wind); this.cloudMat.map.offset.y += dt * 0.0008;
    this.clouds.position.x = camPos.x; this.clouds.position.z = camPos.z;
    // pluie
    this.rain.material.opacity = w.rain * 0.55; this.rain.visible = w.rain > 0.02;
    if (this.rain.visible) {
      const p = this.rain.geometry.attributes.position; const a = p.array; const fall = dt * 28;
      for (let i = 0; i < a.length; i += 6) { a[i + 1] -= fall; a[i + 4] -= fall; if (a[i + 1] < -2) { a[i + 1] += 42; a[i + 4] += 42; } }
      p.needsUpdate = true; this.rain.position.set(camPos.x, camPos.y - 15, camPos.z);
    }
    this.wet = damp(this.wet, w.rain > 0.2 ? 1 : 0, w.rain > 0.2 ? 0.08 : 0.02, dt);
    // éclairs
    if (this.weather === 'storm') { this.lightningT -= dt; if (this.lightningT < 0) { this.lightningT = frand(5, 14); this.flash = 1; if (this.onThunder) setTimeout(() => this.onThunder(), frand(300, 1800)); } }
    this.flash = Math.max(0, this.flash - dt * 3);
    if (this.flash > 0) { this.hemi.intensity += this.flash * 3; }
    // mise à jour de l'environnement réfléchi
    this.envT += dt;
    if (this.envT > 3 && Math.abs(this.hours - this.lastEnvHour) > 0.3) {
      this.envT = 0; this.lastEnvHour = this.hours;
      const eu = this.envSky.material.uniforms; for (const k of ['turbidity', 'rayleigh', 'mieCoefficient', 'mieDirectionalG']) eu[k].value = u[k].value;
      eu.sunPosition.value.copy(this.sunDir);
      this.envScene.background = null;
      const rt = this.pmrem.fromScene(this.envScene, 0.02);
      if (this.envRT) this.envRT.dispose(); this.envRT = rt;
      this.scene.environment = rt.texture;
      this.scene.environmentIntensity = lerp(0.08, 0.55, day) * (1 - w.dark * 0.5);
    }
  }
  get isNight() { return this.nightFactor > 0.5; }
  get clock() { const h = Math.floor(this.hours), m = Math.floor((this.hours - h) * 60); return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`; }
}
