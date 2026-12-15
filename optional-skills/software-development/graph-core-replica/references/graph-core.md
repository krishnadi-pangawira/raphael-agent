# GraphCore / GalaxyCore — the HUD centre visuals, fully reverse-engineered

Everything needed to rebuild or modify the animated core without reading the source again.
Two independent visuals live in `hugo-v2/components/`; both are `"use client"`, dynamically
imported with `{ssr:false}` (WebGL must never render server-side), both driven by the same
prop contract, both throttled by `shared/visible-frames.ts`.

| | `GraphCore.tsx` | `GalaxyCore.tsx` |
|---|---|---|
| Shape | 2,200-node volumetric cloud, linked to nearest neighbours | Deterministic galactic disk, 37,000 stars (19k under 700px) |
| Position update | **CPU** per frame (`live[]` Float32Array, 2,200×3 sin) | **GPU** — vertex shader does all motion, positions are static |
| Edges | Real `LineSegments`, endpoints copied each frame | None (density sells it) |
| Glow | `UnrealBloomPass` post-processing (full-screen) | Second `Points` layer with a soft `exp(-d²)` falloff — **no post-processing** |
| Randomness | `Math.random()` | **Seeded LCG** (`seed=2718`) — identical every load |
| Motion when paused | skips update, still renders | `still && drew && !dirty` → returns without drawing at all |
| Used for | `claude` **and** `raphael` | `codex` only (dormant in a raphael-only HUD) |
| Size | ~22 KB chunk | — |

Both are replicas of another project's aesthetic — `GraphCore`'s own header says
"HUGO reference replica". Budget for taste, not just mechanics.

## The shared prop contract

```ts
mode: "idle" | "working" | "listening" | "speaking" | "error"   // from HUD's autoMode
bgMode: "flat" | "depth" | "grid" | "nebula"                     // GraphCore only
getLevel: () => number | null                                   // real audio RMS, null when silent
paused: boolean                                                  // HUD's "Pause motion"
```

Props land in **refs** (`modeRef.current = mode` on every render) because the three.js
`useEffect` has `[]` deps — it must not rebuild the scene on a prop change. This is the
single most important structural rule: *the scene is built once, and every frame reads
refs.*

## 1. Renderer and camera (GraphCore)

```js
const renderer = new THREE.WebGLRenderer({ antialias: false });   // AA off: bloom hides aliasing, saves fill rate
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));  // cap: the single biggest perf lever
renderer.setSize(mount.clientWidth, mount.clientHeight);
scene.background = new THREE.Color("#0a0909");                    // HUD near-black, not CSS
const camera = new THREE.PerspectiveCamera(45, w/h, 0.1, 100);
camera.position.set(0, 0, 5.7);
const cloud = new THREE.Group(); cloud.position.y = 0.32;         // sits above centre, clear of the MRR block
scene.add(cloud);
```

GalaxyCore instead uses `{alpha:true}` + `setClearColor(0x060708,0)`, `fov 43`, `z=10`,
`zoom 1.12`, and a disk pre-tilted `rotation.set(0.34,-0.12,-0.3)`.

## 2. The node cloud — generation and the GLSL

**Generation (centre-dense, not uniform):**
```js
const r = Math.pow(Math.random(), 0.45) * CLOUD_R;   // CLOUD_R = 1.5, exponent < 1 biases inward
// uniform sphere direction:
const cosT = Math.random()*2-1, sinT = Math.sqrt(1-cosT*cosT), phi = Math.random()*Math.PI*2;
base[i*3]   = sinT*Math.cos(phi)*r;
base[i*3+1] = cosT*r;
base[i*3+2] = sinT*Math.sin(phi)*r;
```
Per-node wander: `freq = 0.3 + rand*0.55`, `phase = rand*2π`, `amp = 0.04 + rand*0.05`
(amplitude in world units — small, so the web reads as a coherent object).

Buffers: `position` (`DynamicDrawUsage`) + `aSeed` (static). N_NODES = 2200, LINKS_PER_NODE = 2.

**Node vertex shader** — perspective sizing plus hub promotion:
```glsl
uniform float uTime; attribute float aSeed; varying float vR; varying float vSeed;
void main() {
  vR = length(position) / 1.50; vSeed = aSeed;
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  float big = step(0.86, fract(aSeed * 7.13));        // ~14% become hubs
  gl_PointSize = (0.5 + big * 0.8) * (58.0 / -mv.z);  // 58.0 = perspective falloff constant
  gl_Position = projectionMatrix * mv;
}
```

**Node fragment shader** — all the character lives here:
```glsl
uniform float uTime, uBoost, uLevel, uHue; uniform vec3 uInner, uOuter;
varying float vR; varying float vSeed;
vec3 hsl2rgb(vec3 hsl) {                                   // HSL in-shader, not three.Color per node
  vec3 rgb = clamp(abs(mod(hsl.x*6.0 + vec3(0.,4.,2.), 6.0) - 3.0) - 1.0, 0.0, 1.0);
  return hsl.z + hsl.y*(rgb - 0.5)*(1.0 - abs(2.0*hsl.z - 1.0));
}
void main() {
  vec2 c = gl_PointCoord - 0.5;
  float alpha = smoothstep(0.5, 0.22, length(c));          // soft round point
  vec3 col = mix(uInner, uOuter, smoothstep(0.0, 0.95, vR));   // core white-hot → outer saturated
  float off = (fract(vSeed*3.17) - 0.5) * 0.22 + 0.04 * sin(uTime*0.9 + vSeed*31.0);
  col = mix(col, hsl2rgb(vec3(fract(uHue+off), 0.8, 0.62)), uLevel * 0.55);   // speech shimmer, ±~40° of accent
  col = mix(col, vec3(1.0), 0.85 * (1.0 - smoothstep(0.05, 0.5, vR)));         // white centre (AFTER shimmer)
  alpha *= 0.3 + 0.7 * (0.5 + 0.5*sin(uTime*(1.0 + vSeed*2.5) + vSeed*43.0)); // twinkle, per-node clock
  alpha *= 1.0 + uLevel*0.45 * sin(vR*9.0 - uTime*5.5);                       // speech ripple outward
  alpha *= uBoost;
  gl_FragColor = vec4(col, clamp(alpha,0.0,1.0) * 0.55);
}
```
Material: `transparent:true, depthWrite:false, blending:THREE.AdditiveBlending` — additive
is what makes overlap read as light rather than paint.

**GalaxyCore's fragment** is the cheap alternative worth copying when you have no
post-processing budget: `core = exp(-d*d*12.0)` + `halo = exp(-d*d*3.5)*0.30`, and a
second `Points` layer reusing a cloned material with `uBloom:1` to give bright stars a soft
edge. Sizes are pushed into an `aSize` attribute (`sizes[i] = rand>0.968 ? 7+rand*10 : 0.8+pow(rand,2.6)*3`)
so ~3% are giants — that variance is what makes a starfield read as a starfield.

## 3. Edges — nearest neighbours, computed once

O(n²) at init (~4.8M distance checks, acceptable): for each node keep its `LINKS_PER_NODE`
nearest by squared distance, insertion-sorted into a tiny top-K, deduped by `${i}:${j}` key.
`E` edges → `Float32Array(E*6)`, positions marked dynamic.

Per frame the **edge buffer is rewritten from the node buffer**, which is the whole trick —
links are real geometry that follow the drift rather than a fixed wireframe. Cost: E×6 float
writes/frame, no allocation.

## 4. Background layers (all additive sprites/points, `depthWrite:false`)

| Layer | What | Visibility |
|---|---|---|
| halo | `Sprite` + radial `CanvasTexture`, scale 3.0, inside the cloud | always; follows `uOuter` colour, `opacity 0.08 + level*0.1` |
| bgGlow | same texture, scale 9, at `z=-2.2` | `bgMode !== "flat"` |
| dust | 420 `Points`, strictly `z < -2.5`, size 0.018 | `bgMode !== "flat"`; rolls `rotation.z = t*0.008` |
| grid | perspective floor, `GHALF 11`, `GSTEP 0.55`, `GY -2.4`, `fog:true` | `bgMode === "grid"` |
| nebula | 20×11.5 plane at `z=-3.2`, **4-octave fbm** in GLSL, edge-faded so the plane corners never show | `bgMode === "nebula"` |

The dust z-clamp matters — without it points drift toward the camera and balloon up.

`glowTexture()`: a 256² canvas, `createRadialGradient`, stops `1 / 0.4 / 0.08 / 0` at
`0 / 0.25 / 0.6 / 1`. Reused by both halo and bgGlow.

## 5. Post-processing (GraphCore only)

```js
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(w,h), 0.45 /*strength*/, 0.5 /*radius*/, 0.2 /*threshold*/);
composer.addPass(bloom);
composer.addPass(new OutputPass());
```
`composer.setSize()` on resize alongside `renderer.setSize()`. `bloom.strength` is
animated (`0.45 + level*0.35`) so speech physically brightens the glow. This is a
full-screen pass — it is the main reason GalaxyCore exists as the cheap variant.

## 6. The render loop

```js
const tick = () => {
  if (document.hidden || ((pausedRef.current || matchMedia("(prefers-reduced-motion: reduce)").matches) && raf)) { raf = frames.request(tick); return; }
  const t = clock.getElapsedTime();
  const dt = Math.min(t - lastT, 0.1); lastT = t;      // clamp: a background tab must not jump the sim
  ...
}
```

**Voice envelope** (asymmetric — fast attack, soft release):
```js
let targetLevel = 0;
if (modeRef.current === "speaking") targetLevel = getLevelRef.current?.() ?? fakeSpeechLevel();
level += (targetLevel - level) * (targetLevel > level ? 0.5 : 0.12);
```
`fakeSpeechLevel()` — the no-audio stand-in, syllable bursts with a gate:
```js
const t = performance.now()*0.001;
const gate = Math.sin(t*0.9) > -0.6 ? 1 : 0.08;
const syllables = (0.45 + 0.55*Math.sin(t*6.1)) * (0.4 + 0.6*Math.sin(t*2.3));
return gate * Math.max(0, syllables);
```

**Real audio** (`shared/voice-session.ts`), 0..1, null when not speaking:
```js
getLevel(){ if(this.mode!=='speaking'||!this.analyser||!this.samples) return null;
  this.analyser.getByteTimeDomainData(this.samples);
  let sum=0; for(const v of this.samples) sum += ((v-128)/128)**2;
  return Math.min(1, Math.sqrt(sum/this.samples.length) * 3.2); }   // ×3.2 gain — raw RMS is far too quiet
```

**Speed integration (do not use `t*speed`).** `simT += dt*speed` and all drift/rotation
sample `simT`; multiplying wall-clock by a lerping speed snaps the whole scene on a mode
flip. `speed` itself lerps at 0.03 toward `FEELS[mode].speed`.

**Mode table** (`FEELS`) — speed / brightness / hue-rate multipliers:
| mode | speed | boost | hueRate |
|---|---|---|---|
| idle | 1 | 1 | 1 |
| working | 1.7 | 1.25 | 2.2 |
| listening | 1.2 | 1.1 | 0.6 |
| speaking | 1.3 | 1.15 | 1 |
| error | 1.8 | 1.2 | 0 (locks hue) |

**Per-frame uniform writes:** `uTime=t`, `uLevel=level`, `uHue=h`,
`uBoost = feel.boost * (1 + level*0.6)`, `edgeMat.opacity = 0.11 + 0.05*sin(t*0.7) + level*0.22`.
Palette lerps slowly toward target (`lerp(...,0.06)`) so the voyage is smooth.

**Camera / cloud:** `cloud.rotation.y = simT*0.1`, `cloud.rotation.x = sin(t*0.07)*0.08 + target.y*0.25`,
`camera.position += (target*…)*0.04` then `camera.lookAt(0,0.32,0)`.

## 7. The colour system — one CSS variable drives the whole HUD

`hue` advances at `dt * (0.014*feel.hueRate + level*0.05)` — **~71 seconds per full lap** —
and every frame:
```js
const deg = Math.round(h*360);
if (deg !== lastDeg) { lastDeg = deg; document.documentElement.style.setProperty("--accent-h", String(deg)); }
```
So the 3D cloud and the DOM accents are the *same* colour at all times. Any rebuild must
keep this line or the chrome and the graph drift apart. `error` parks on `ERROR_HUE = 0.015`.

Initial palette: `uInner = HSL(0.62, .65, .84)` (near-white blue), `uOuter = HSL(0.62, .85, .45)`,
edge `HSL(0.62, .8, .55)`. The pink/magenta you sometimes see is just the voyage passing
through — it is not a theme.

## 8. Throttling — three independent gates

1. **`visibleFrames(element)`** (`obsidian-v2/shared/visible-frames.ts`): only schedules rAF
   when the element has client rects *and* the document is visible, via `IntersectionObserver`
   + `ResizeObserver` + `visibilitychange`. It keeps the *last* callback and re-schedules —
   retained rendering without scheduling. `frames.request(tick)` replaces `requestAnimationFrame`.
2. **`prefers-reduced-motion`** and the HUD's `paused` prop — checked inside `tick`.
3. **`dt` clamp** (`Math.min(t-lastT, 0.1)`) so a hidden tab cannot jump the simulation.

`watchWebGLContext()` in the same file handles `webglcontextlost`/`restored` (hides the
canvas, sets `dataset.webglState`, resumes frames on restore). **GraphCore does not use it —
GalaxyCore does** (it has an explicit `unavailable` fallback message). A rebuilt GraphCore
should adopt GalaxyCore's version: GPU resets are real on Linux/llvmpipe.

## 9. Disposal checklist (the export of `useEffect`)

Dispose every geometry, material, texture, the composer and the renderer, and
`mount.removeChild(renderer.domElement)`. Miss one and the GPU memory leak is silent until
the tab dies. `frames.dispose()` first (it cancels the pending frame). Both window listeners
must be removed — `mousemove` is on `window`, not the mount, so it survives a React unmount.

## 10. Build order for a replica

1. React shell: a `div` + `useRef`, `dynamic(...,{ssr:false})`, refs for every prop, `[]` deps.
2. Renderer + camera + `THREE.Group` offset up by 0.32.
3. `Points` with the two shaders above and additive blending. Nothing else — it already looks right.
4. Nearest-neighbour edges once; copy node positions into the edge buffer each frame.
5. `requestAnimationFrame` loop: refs → envelope → `simT` → rewrite both buffers → uniforms → render.
6. Add `visibleFrames` and the `dt` clamp.
7. Add bloom only if the target machine can afford it; otherwise GalaxyCore's second-layer trick.
8. Wire `--accent-h` last.
9. Halo + bgGlow last — polish, not structure.

## 11. Ranked modification points

| Want to change | Edit |
|---|---|
| Density | `N_NODES` (2200) — the O(n²) edge pass scales badly past ~4k; raise `LINKS_PER_NODE` instead |
| Web thickness | `edgeMat.opacity` (0.14) and the per-frame `0.11 + 0.05*sin + level*0.22` |
| Speed character | `FEELS[mode].speed`, and the `0.03` lerp for how fast a mode change takes |
| Colour lap time | the `0.014` constant (~71s); `level*0.05` is how much speech hurries it |
| Node size | the `58.0` in the vertex shader, and `(0.5 + big*0.8)` |
| Hub fraction | `step(0.86, fract(aSeed*7.13))` — 0.86 ≈ 14% |
| Core whiteness | `0.85 * (1 - smoothstep(0.05, 0.5, vR))` |
| Twinkle amount | `0.3 + 0.7*(...)` |
| Speech reach | `sin(vR*9.0 - uTime*5.5)` — the 9.0 is ring count, 5.5 wave speed |
| Perf first | pixel-ratio cap (1.75 → 1), then bloom off, then `N_NODES` down |

## 12. Pitfalls that cost time

- **Never put props in the effect deps.** The scene is ~2,200 nodes + 4,400 edges + a bloom
  pass; rebuilding it on every mode change stutters visibly. Refs, always.
- **`t*speed` snaps.** Use a speed-integrated clock.
- **Forgetting `depthWrite:false`** makes additive blending sort incorrectly and the cloud
  goes muddy.
- **Bloom without a `threshold`** blooms the white core into a white screen. 0.2 is deliberate.
- **`Math.random()` in generation** means the cloud differs every reload — intended for
  GraphCore, wrong for anything that must look identical (GalaxyCore uses a seeded LCG
  exactly for this).
- **The white-centre mix must come after the shimmer mix**, or the core instead of staying
  white while speaking picks up the shimmer hue.
- **Chrome coupling:** if `--accent-h` stops updating, the HUD accents freeze while the cloud
  keeps voyaging. It is the only thing tying them together.