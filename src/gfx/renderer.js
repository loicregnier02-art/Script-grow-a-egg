// Rendu : WebGL2, ombres douces, tone mapping ACES, bloom HDR et étalonnage "manga" (menace, Heure Dorée...).
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { setAnisotropy } from './textures.js';

const GradeShader = {
  uniforms: {
    tDiffuse: { value: null }, uTime: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) },
    uSat: { value: 1.12 }, uContrast: { value: 1.06 }, uVignette: { value: 0.32 },
    uMenace: { value: 0 }, uGold: { value: 0 }, uFlash: { value: 0 }, uDamage: { value: 0 },
    uSpeed: { value: 0 }, uFreeze: { value: 0 }, uGrain: { value: 0.035 }, uFade: { value: 0 },
    uTint: { value: new THREE.Vector3(1, 1, 1) },
  },
  vertexShader: /* glsl */`varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse; uniform float uTime,uSat,uContrast,uVignette,uMenace,uGold,uFlash,uDamage,uSpeed,uFreeze,uGrain,uFade; uniform vec2 uRes; uniform vec3 uTint;
    varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
    vec3 hueShift(vec3 c, float a){ const vec3 k=vec3(0.57735); float ca=cos(a); return c*ca+cross(k,c)*sin(a)+k*dot(k,c)*(1.0-ca); }
    void main(){
      vec2 uv=vUv; vec2 cc=uv-0.5;
      // aberration chromatique légère, plus forte en vitesse/menace
      float ab=0.0009+uSpeed*0.004+uMenace*0.003+uDamage*0.004;
      vec3 col; col.r=texture2D(tDiffuse,uv+cc*ab).r; col.g=texture2D(tDiffuse,uv).g; col.b=texture2D(tDiffuse,uv-cc*ab).b;
      // flou radial de vitesse
      if(uSpeed>0.01){ vec3 acc=col; for(int i=1;i<6;i++){ acc+=texture2D(tDiffuse,uv-cc*float(i)*0.012*uSpeed).rgb; } col=mix(col,acc/6.0,smoothstep(0.1,0.5,length(cc))*uSpeed); }
      col*=uTint;
      float l=dot(col,vec3(0.299,0.587,0.114));
      col=mix(vec3(l),col,uSat);
      col=(col-0.5)*uContrast+0.5;
      // MENACE : palette violet/vert, trame manga, assombrissement
      if(uMenace>0.001){
        vec3 m=hueShift(col,uMenace*2.2); m=mix(m,vec3(l)*vec3(0.9,0.6,1.3),0.35);
        vec2 g=gl_FragCoord.xy/6.0; float dots=length(fract(g)-0.5); float tone=1.0-l;
        float ht=smoothstep(tone*0.55,tone*0.55+0.08,dots);
        m=mix(m*0.65,m,ht);
        col=mix(col,m,uMenace);
      }
      // HEURE DORÉE : sépia doré et halo
      if(uGold>0.001){
        vec3 g=vec3(l)*vec3(1.35,1.05,0.55)+vec3(0.06,0.03,0.0);
        float rings=0.5+0.5*sin(length(cc)*60.0-uTime*6.0);
        g+=vec3(0.15,0.1,0.0)*rings*smoothstep(0.2,0.7,length(cc));
        col=mix(col,g,uGold*0.85);
      }
      // ARRÊT DU TEMPS : négatif désaturé
      if(uFreeze>0.001){ vec3 f=vec3(1.0)-vec3(l); f=mix(f,vec3(l*0.6,l*0.5,l*0.9),0.5); col=mix(col,f,uFreeze); }
      // dégâts : bords rouges pulsés
      float vig=smoothstep(0.85,0.2,length(cc)*(1.0+uVignette));
      col*=mix(1.0,vig,0.85);
      col=mix(col,vec3(0.6,0.0,0.02),uDamage*smoothstep(0.25,0.75,length(cc))*(0.75+0.25*sin(uTime*10.0)));
      // grain filmique
      col+=(h(uv*uRes+fract(uTime))-0.5)*uGrain;
      col=mix(col,vec3(1.0),uFlash);
      col=mix(col,vec3(0.0),uFade);
      gl_FragColor=vec4(col,1.0);
    }`,
};

export class Renderer {
  constructor(container, settings) {
    this.settings = settings;
    const r = this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', stencil: false });
    r.outputColorSpace = THREE.SRGBColorSpace;
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.0;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFSoftShadowMap;
    container.appendChild(r.domElement);
    setAnisotropy(Math.min(8, r.capabilities.getMaxAnisotropy()));
    this.canvas = r.domElement;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.1, 4000);
    this.composer = null;
    this.applyQuality();
    addEventListener('resize', () => this.resize());
  }
  applyQuality() {
    const q = this.settings.quality; // 0 bas, 1 moyen, 2 élevé, 3 ultra
    const pr = Math.min(devicePixelRatio, [0.75, 1, 1.25, 2][q]);
    this.renderer.setPixelRatio(pr);
    this.renderer.setSize(innerWidth, innerHeight);
    const w = Math.floor(innerWidth * pr), h = Math.floor(innerHeight * pr);
    const rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: q >= 2 ? 4 : q === 1 ? 2 : 0 });
    if (this.composer) this.composer.dispose();
    this.composer = new EffectComposer(this.renderer, rt);
    this.composer.setPixelRatio(pr); this.composer.setSize(innerWidth, innerHeight);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.3, 0.45, 2.6);
    this.bloom.enabled = q >= 1;
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());
    this.grade = new ShaderPass(GradeShader);
    this.grade.uniforms.uRes.value.set(w, h);
    this.composer.addPass(this.grade);
    this.drawDistance = [420, 650, 900, 1300][q];
    this.camera.far = 5000; this.camera.updateProjectionMatrix();
  }
  resize() {
    this.camera.aspect = innerWidth / innerHeight; this.camera.updateProjectionMatrix();
    this.renderer.setSize(innerWidth, innerHeight);
    this.composer.setSize(innerWidth, innerHeight);
    const pr = this.renderer.getPixelRatio();
    this.grade.uniforms.uRes.value.set(innerWidth * pr, innerHeight * pr);
  }
  get u() { return this.grade.uniforms; }
  render(t) { this.u.uTime.value = t; this.composer.render(); }
}
