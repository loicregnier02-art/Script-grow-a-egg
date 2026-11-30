// Caméra 3e personne : orbite souris, anti-collision avec les bâtiments, mode véhicule,
// plans cinématiques (dialogues, poses), tremblements.
import * as THREE from 'three';
import { clamp, damp, dampAngle, lerp } from '../core/util.js';

export class CameraRig {
  constructor(G) {
    this.G = G; this.cam = G.camera;
    this.yaw = Math.PI; this.pitch = 0.25; this.dist = 4.2; this.targetDist = 4.2;
    this.pos = new THREE.Vector3(0, 5, -5); this.look = new THREE.Vector3();
    this.shakeA = 0; this.mode = 'follow'; this.cine = null; this.fov = 62; this.targetFov = 62;
    this.vehYaw = 0; this.autoCenterT = 0; this.zoom = 1;
  }
  shake(a) { this.shakeA = Math.max(this.shakeA, a); }
  setCine(pos, look, fov = 45, speed = 4) { this.cine = { pos: pos.clone(), look: look.clone(), fov, speed }; this.mode = 'cine'; }
  clearCine() { this.cine = null; this.mode = 'follow'; }
  input(dx, dy, sens, invert) {
    this.yaw -= dx * 0.0022 * sens; this.pitch += dy * 0.0022 * sens * (invert ? -1 : 1);
    this.pitch = clamp(this.pitch, -0.9, 1.25);
    if (dx || dy) this.autoCenterT = 2.5;
  }
  update(dt, realDt) {
    const G = this.G, P = G.player; const cam = this.cam;
    let wantPos, wantLook;
    this.autoCenterT -= realDt;
    if (this.mode === 'cine' && this.cine) {
      wantPos = this.cine.pos; wantLook = this.cine.look; this.targetFov = this.cine.fov;
      const k = this.cine.speed;
      this.pos.lerp(wantPos, 1 - Math.exp(-k * realDt)); this.look.lerp(wantLook, 1 - Math.exp(-k * 1.4 * realDt));
    } else {
      const veh = P.vehicle;
      let target;
      if (veh) {
        target = new THREE.Vector3(veh.pos.x, veh.pos.y + 1.4 + veh.spec.h * 0.4, veh.pos.z);
        // recentrage automatique derrière le véhicule
        if (this.autoCenterT < 0 && veh.speedAbs > 3) this.yaw = dampAngle(this.yaw, veh.heading + (veh.fwdSpeed < -1 ? 0 : Math.PI), 2.2, realDt);
        this.targetDist = (6.5 + veh.spec.len * 0.6) * this.zoom; this.targetFov = 62 + clamp(veh.speedAbs - 15, 0, 30) * 0.5;
      } else {
        target = new THREE.Vector3(P.pos.x, P.pos.y + 1.55, P.pos.z);
        const sprint = P.sprinting ? 1 : 0;
        this.targetDist = (G.stand?.active ? 4.8 : 4.0) * this.zoom + sprint * 0.6; this.targetFov = 62 + sprint * 6;
        // décalage épaule
        const right = new THREE.Vector3(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
        target.addScaledVector(right, -0.55);
      }
      this.dist = damp(this.dist, this.targetDist, 5, realDt);
      const off = new THREE.Vector3(Math.sin(this.yaw) * Math.cos(this.pitch), Math.sin(this.pitch), Math.cos(this.yaw) * Math.cos(this.pitch));
      wantPos = target.clone().addScaledVector(off, this.dist);
      // anti-collision
      const t = G.col.raycast(target.x, target.y, target.z, wantPos.x, wantPos.y, wantPos.z);
      if (t < 1) wantPos = target.clone().lerp(wantPos, Math.max(0.12, t - 0.06));
      const gh = G.col.groundAt(wantPos.x, wantPos.z, wantPos.y) + 0.35; if (wantPos.y < gh) wantPos.y = gh;
      this.pos.copy(wantPos); this.look.copy(target);
    }
    this.fov = damp(this.fov, this.targetFov, 4, realDt);
    cam.fov = this.fov; cam.updateProjectionMatrix();
    cam.position.copy(this.pos);
    if (this.shakeA > 0.001) {
      const s = this.shakeA; cam.position.x += (Math.random() - 0.5) * s; cam.position.y += (Math.random() - 0.5) * s; cam.position.z += (Math.random() - 0.5) * s;
      this.shakeA = damp(this.shakeA, 0, 7, realDt);
    }
    cam.lookAt(this.look);
  }
  // direction "avant" de la caméra projetée au sol
  get forward() { return new THREE.Vector3(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)); }
  get right() { return new THREE.Vector3(Math.cos(this.yaw), 0, -Math.sin(this.yaw)); }
}
