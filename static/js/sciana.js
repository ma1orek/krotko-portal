// Krótko: obracająca się ściana kadrów z prawdziwych rolek (strona główna).
// Ładuje się tylko na stronie głównej, rysuje tylko wtedy, gdy hero jest widoczne.
const dane = JSON.parse(document.getElementById('sciana-dane').textContent);
const plotno = document.getElementById('scena');
const hero = plotno.closest('.hero');
const dymek = document.getElementById('scena-tytul');
const spokojnie = matchMedia('(prefers-reduced-motion: reduce)').matches;

function maWebGL() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch (e) { return false; }
}

if (maWebGL()) start();

async function start() {
  const THREE = await import(dane.three);
  const renderer = new THREE.WebGLRenderer({ canvas: plotno, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75));
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  renderer.setClearColor(0x000000, 1);

  const scena = new THREE.Scene();
  const kamera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);

  const atlas = await new THREE.TextureLoader().loadAsync(dane.atlas);
  atlas.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  atlas.generateMipmaps = true;
  atlas.minFilter = THREE.LinearMipmapLinearFilter;

  const KOLORY = { fakty: [0.89, 0.2, 0.18], historia: [0.95, 0.56, 0.13], nauka: [0.13, 0.69, 0.9] };
  const R = 7.2, W = 1.5, H = W * 16 / 9, ODSTEP = 0.2;
  const KOL = Math.floor((2 * Math.PI * R) / (W + ODSTEP));
  const RZEDY = 5;
  const ile = KOL * RZEDY;
  const n = dane.kafle.length;

  const geo = new THREE.PlaneGeometry(W, H);
  const aKafel = new Float32Array(ile), aKolor = new Float32Array(ile * 3), aIdx = new Float32Array(ile);
  const mapa = [];
  for (let c = 0, i = 0; c < KOL; c++) {
    for (let r = 0; r < RZEDY; r++, i++) {
      const k = (c * 5 + r * 11) % n;
      aKafel[i] = k; aIdx[i] = i; mapa[i] = k;
      const kol = KOLORY[dane.kafle[k].d] || [1, 1, 1];
      aKolor.set(kol, i * 3);
    }
  }
  geo.setAttribute('aKafel', new THREE.InstancedBufferAttribute(aKafel, 1));
  geo.setAttribute('aKolor', new THREE.InstancedBufferAttribute(aKolor, 3));
  geo.setAttribute('aIdx', new THREE.InstancedBufferAttribute(aIdx, 1));

  const mat = new THREE.ShaderMaterial({
    transparent: true,
    uniforms: {
      uAtlas: { value: atlas },
      uSiatka: { value: new THREE.Vector2(dane.k, dane.r) },
      uWymiar: { value: new THREE.Vector2(W, H) },
      uNad: { value: -1 },
      uBliz: { value: 8 }, uDal: { value: 17 },
      uCzas: { value: 0 }
    },
    vertexShader: `
      attribute float aKafel; attribute vec3 aKolor; attribute float aIdx;
      uniform float uNad; uniform float uBliz; uniform float uDal;
      varying vec2 vUv; varying float vK; varying vec3 vKolor; varying float vMgla; varying float vNad;
      void main(){
        vUv = uv; vK = aKafel; vKolor = aKolor;
        vNad = abs(aIdx - uNad) < 0.5 ? 1.0 : 0.0;
        vec3 p = position * (1.0 + 0.07 * vNad);
        vec4 mv = modelViewMatrix * instanceMatrix * vec4(p, 1.0);
        vMgla = smoothstep(uBliz, uDal, -mv.z);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      uniform sampler2D uAtlas; uniform vec2 uSiatka; uniform vec2 uWymiar;
      varying vec2 vUv; varying float vK; varying vec3 vKolor; varying float vMgla; varying float vNad;
      float zaokr(vec2 p, vec2 b, float r){ vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
      void main(){
        vec2 kom = vec2(mod(vK, uSiatka.x), floor(vK / uSiatka.x));
        vec2 t = clamp(vUv, 0.004, 0.996);
        vec2 uv = vec2((kom.x + t.x) / uSiatka.x, 1.0 - (kom.y + 1.0 - t.y) / uSiatka.y);
        vec3 c = texture2D(uAtlas, uv).rgb;
        if (vUv.y > 0.975) c = vKolor;
        float d = zaokr((vUv - 0.5) * uWymiar, uWymiar * 0.5, 0.09);
        float a = 1.0 - smoothstep(-0.012, 0.0, d);
        float jasn = mix(0.92, 0.08, vMgla) + 0.25 * vNad;
        gl_FragColor = vec4(c * jasn, a);
      }`
  });

  const sciana = new THREE.InstancedMesh(geo, mat, ile);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1), v = new THREE.Vector3();
  const os = new THREE.Vector3(0, 1, 0);
  for (let c = 0, i = 0; c < KOL; c++) {
    const kat = (c / KOL) * Math.PI * 2;
    for (let r = 0; r < RZEDY; r++, i++) {
      const y = (r - (RZEDY - 1) / 2) * (H + ODSTEP) + (c % 2 ? (H + ODSTEP) / 2 : 0);
      v.set(Math.sin(kat) * R, y, Math.cos(kat) * R);
      q.setFromAxisAngle(os, kat);
      m.compose(v, q, s);
      sciana.setMatrixAt(i, m);
    }
  }
  const grupa = new THREE.Group();
  grupa.add(sciana);
  grupa.rotation.z = -0.14;
  grupa.rotation.x = 0.06;
  scena.add(grupa);

  let szer = 1, wys = 1, przesun = 0;
  function rozmiar() {
    const r = hero.getBoundingClientRect();
    szer = Math.max(1, r.width); wys = Math.max(1, r.height);
    renderer.setSize(szer, wys, false);
    kamera.aspect = szer / wys;
    const waski = szer < 820;
    kamera.fov = waski ? 58 : 42;
    przesun = waski ? 0 : Math.min(5.2, (szer / wys) * 2.4);
    grupa.position.x = przesun;
    kamera.updateProjectionMatrix();
  }
  rozmiar();
  addEventListener('resize', rozmiar);

  const mysz = { x: 0, y: 0, cx: 0, cy: 0, px: -9, py: -9 };
  let przewin = 0;
  hero.addEventListener('pointermove', (e) => {
    const r = hero.getBoundingClientRect();
    mysz.x = (e.clientX - r.left) / r.width * 2 - 1;
    mysz.y = (e.clientY - r.top) / r.height * 2 - 1;
    mysz.px = e.clientX - r.left; mysz.py = e.clientY - r.top;
    szukaj = true;
  });
  hero.addEventListener('pointerleave', () => { mysz.x = mysz.y = 0; ustawNad(-1); });

  const ray = new THREE.Raycaster(), wsk = new THREE.Vector2();
  let szukaj = false, nad = -1;
  function trafienie(x, y) {
    if (document.elementFromPoint(x + hero.getBoundingClientRect().left, y + hero.getBoundingClientRect().top) !== plotno) return -1;
    wsk.set(x / szer * 2 - 1, -(y / wys) * 2 + 1);
    ray.setFromCamera(wsk, kamera);
    const t = ray.intersectObject(sciana, false)[0];
    if (!t || t.instanceId == null) return -1;
    return t.instanceId;
  }
  function ustawNad(i) {
    if (i === nad) return;
    nad = i;
    mat.uniforms.uNad.value = i;
    plotno.style.cursor = i >= 0 ? 'pointer' : '';
    if (dymek) {
      if (i >= 0) { dymek.textContent = dane.kafle[mapa[i]].t; dymek.hidden = false; }
      else dymek.hidden = true;
    }
  }
  plotno.addEventListener('click', (e) => {
    const r = hero.getBoundingClientRect();
    const i = trafienie(e.clientX - r.left, e.clientY - r.top);
    if (i >= 0) location.href = dane.kafle[mapa[i]].u;
  });

  let widac = true, czas = performance.now(), obrot = 0;
  new IntersectionObserver((w) => { widac = w[0].isIntersecting; if (widac) petla(); }, { threshold: 0 }).observe(hero);
  addEventListener('scroll', () => { przewin = Math.min(1, Math.max(0, scrollY / wys)); }, { passive: true });

  let pierwsza = true, biegnie = false;
  function klatka(teraz) {
    const dt = Math.min(0.05, (teraz - czas) / 1000); czas = teraz;
    if (!spokojnie) obrot += dt * (0.055 + przewin * 0.25);
    grupa.rotation.y = obrot;
    mysz.cx += (mysz.x - mysz.cx) * 0.05; mysz.cy += (mysz.y - mysz.cy) * 0.05;
    kamera.position.set(przesun * 0.35 + mysz.cx * 0.9, -mysz.cy * 0.6 - przewin * 1.5, R + 9.5 + przewin * 3);
    kamera.lookAt(przesun * 0.85, 0, 0);
    mat.uniforms.uBliz.value = kamera.position.z - R - 0.5;
    mat.uniforms.uDal.value = kamera.position.z + R * 0.35;
    if (szukaj && dymek) {
      szukaj = false;
      ustawNad(trafienie(mysz.px, mysz.py));
      if (nad >= 0) { dymek.style.transform = `translate(${mysz.px + 18}px, ${mysz.py + 18}px)`; }
    }
    renderer.render(scena, kamera);
    if (pierwsza) { pierwsza = false; hero.classList.add('scena-gotowa'); }
  }
  function petla() {
    if (biegnie) return;
    biegnie = true;
    const krok = (t) => {
      if (!widac || document.hidden) { biegnie = false; return; }
      klatka(t);
      if (spokojnie && !szukaj) { biegnie = false; return; }
      requestAnimationFrame(krok);
    };
    requestAnimationFrame(krok);
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { czas = performance.now(); petla(); } });
  if (spokojnie) hero.addEventListener('pointermove', petla);
  petla();
}
