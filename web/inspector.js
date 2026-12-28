import * as THREE from 'three';
import { OrbitControls } from './vendor/three/controls/OrbitControls.js';
import { GLTFLoader } from './vendor/three/loaders/GLTFLoader.js';
import { RoomEnvironment } from './vendor/three/environments/RoomEnvironment.js';

const MODELS = [
  { id: 'sedan_amber', label: 'Sedan', path: './assets/vehicles/sedan_amber.glb', category: 'Vehicle' },
  { id: 'bike_alpha', label: 'Bike Alpha', path: './assets/vehicles/bike_alpha.glb', category: 'Vehicle' },
  { id: 'auto_rickshaw', label: 'Auto Rickshaw', path: './assets/vehicles/auto_rickshaw.glb', category: 'Vehicle' },
  { id: 'jaipur_haveli', label: 'Jaipur Haveli', path: './assets/buildings/jaipur_haveli.glb', category: 'Building' },
  { id: 'surya_pol_gate', label: 'Surya Pol Gate', path: './assets/buildings/surya_pol_gate.glb', category: 'Landmark' },
  { id: 'ragav_alpha', label: 'Ragav (Alpha)', path: './assets/characters/ragav_alpha.glb', category: 'Character' },
  { id: 'npc_female', label: 'NPC Female', path: './assets/characters/npc_female.glb', category: 'Character' },
  { id: 'sports_coupe', label: 'Sports Coupe', path: './assets/vehicles/sports_coupe.glb', category: 'Vehicle' },
  { id: 'crimson_gt_coupe', label: 'Crimson GR Coupe', path: './assets/vehicles/crimson_gt_coupe.glb', category: 'Vehicle' },
  { id: 'scooter_jupiter', label: 'Jupiter Scooter', path: './assets/vehicles/scooter_jupiter.glb', category: 'Vehicle' },
  { id: 'bike_splendor', label: 'Splendor Bike', path: './assets/vehicles/bike_splendor.glb', category: 'Vehicle' },
  { id: 'ak74_alpha', label: 'AK-74M', path: './assets/weapons/ak74_alpha.glb', category: 'Weapon' },
  { id: 'scar_tan_rifle', label: 'SCAR-H Tan', path: './assets/weapons/scar_tan_rifle.glb', category: 'Weapon' },
  { id: 'ump_tactical_smg', label: 'UMP-45 Optic', path: './assets/weapons/ump_tactical_smg.glb', category: 'Weapon' }
];

const TEXTURE_SETS = [
  {
    id: 'jaipur_sandstone',
    label: 'Jaipur Pink Sandstone',
    albedo: './assets/textures/jaipur_sandstone_albedo.png',
    normal: './assets/textures/jaipur_sandstone_normal.png',
    roughness: './assets/textures/jaipur_sandstone_roughness.png',
    ao: './assets/textures/jaipur_sandstone_ao.png',
    metalness: 0.0
  },
  {
    id: 'asphalt_road',
    label: 'Indian Asphalt Road',
    albedo: './assets/textures/asphalt_road_albedo.png',
    normal: './assets/textures/asphalt_road_normal.png',
    roughness: './assets/textures/asphalt_road_roughness.png',
    ao: null,
    metalness: 0.0
  },
  {
    id: 'aravalli_earth',
    label: 'Aravalli Arid Earth',
    albedo: './assets/textures/aravalli_earth_albedo.png',
    normal: './assets/textures/aravalli_earth_normal.png',
    roughness: './assets/textures/aravalli_earth_roughness.png',
    ao: null,
    metalness: 0.0
  },
  {
    id: 'vehicle_paint',
    label: 'Saffron Metallic Paint',
    albedo: './assets/textures/vehicle_paint_albedo.png',
    normal: './assets/textures/vehicle_paint_normal.png',
    roughness: './assets/textures/vehicle_paint_orm.png',
    ao: './assets/textures/vehicle_paint_orm.png',
    metalness: 0.85,
    isOrm: true
  },
  {
    id: 'ragav_character',
    label: 'Ragav Character PBR',
    albedo: './assets/textures/ragav_albedo.png',
    normal: './assets/textures/ragav_normal.png',
    roughness: './assets/textures/ragav_orm.png',
    ao: './assets/textures/ragav_orm.png',
    metalness: 0.25,
    isOrm: true
  },
  {
    id: 'sports_coupe_pbr',
    label: 'Sports Coupe PBR',
    albedo: './assets/textures/coupe_albedo.png',
    normal: './assets/textures/coupe_normal.png',
    roughness: './assets/textures/coupe_orm.png',
    ao: './assets/textures/coupe_orm.png',
    metalness: 0.85,
    isOrm: true
  },
  {
    id: 'tvs_jupiter_pbr',
    label: 'TVS Jupiter PBR',
    albedo: './assets/textures/jupiter_albedo.png',
    normal: './assets/textures/jupiter_normal.png',
    roughness: './assets/textures/jupiter_orm.png',
    ao: './assets/textures/jupiter_orm.png',
    metalness: 0.85,
    isOrm: true
  },
  {
    id: 'hero_splendor_pbr',
    label: 'Hero Splendor PBR',
    albedo: './assets/textures/splendor_albedo.png',
    normal: './assets/textures/splendor_normal.png',
    roughness: './assets/textures/splendor_orm.png',
    ao: './assets/textures/splendor_orm.png',
    metalness: 0.85,
    isOrm: true
  }
];

const canvas = document.getElementById('gl-canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 500);
camera.position.set(4.5, 3.0, 5.5);

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.07;

const hemiLight = new THREE.HemisphereLight(0xffe9d2, 0x263244, 0.55);
scene.add(hemiLight);

const sunLight = new THREE.DirectionalLight(0xfff1dd, 2.1);
sunLight.position.set(10, 16, 8);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(1024, 1024);
scene.add(sunLight);

const gridHelper = new THREE.GridHelper(32, 32, 0x42516e, 0x242c3d);
scene.add(gridHelper);

const loader = new GLTFLoader();
const texLoader = new THREE.TextureLoader();

let currentRoot = null;
let bboxHelper = null;
let currentMode = 'models';
let wireframeEnabled = false;
let autoRotateEnabled = true;

// DOM refs
const modelPillsEl = document.getElementById('model-pills');
const texPillsEl = document.getElementById('texture-pills');
const statusChip = document.getElementById('status-chip');
const statTris = document.getElementById('stat-tris');
const statVerts = document.getElementById('stat-verts');
const statMeshes = document.getElementById('stat-meshes');
const statSize = document.getElementById('stat-size');
const statDims = document.getElementById('stat-dims');
const statBudget = document.getElementById('stat-budget');
const matListEl = document.getElementById('material-list');
const texGridEl = document.getElementById('texture-grid');
const modelCardEl = document.getElementById('model-audit-card');
const texCardEl = document.getElementById('texture-audit-card');
const texControlsEl = document.getElementById('tex-controls');

function resize() {
  const rect = canvas.parentElement.getBoundingClientRect();
  const w = Math.max(1, Math.floor(rect.width));
  const h = Math.max(1, Math.floor(rect.height));
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();

function clearCurrentObject() {
  if (currentRoot) {
    scene.remove(currentRoot);
    currentRoot = null;
  }
  if (bboxHelper) {
    scene.remove(bboxHelper);
    bboxHelper = null;
  }
}

function frameObject(obj) {
  const box = new THREE.Box3().setFromObject(obj);
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);

  const maxDim = Math.max(size.x, size.y, size.z, 1.0);
  const dist = maxDim * 1.65;
  controls.target.copy(center);
  camera.position.set(center.x + dist * 0.85, center.y + dist * 0.55, center.z + dist * 0.95);
  controls.update();

  if (document.getElementById('toggle-bbox').checked) {
    bboxHelper = new THREE.Box3Helper(box, 0xff8a2b);
    scene.add(bboxHelper);
  }
  return size;
}

function auditModel(root, fileBytes) {
  let tris = 0;
  let verts = 0;
  let meshes = 0;
  const materialsMap = new Map();

  root.traverse((child) => {
    if (child.isMesh) {
      meshes += 1;
      child.castShadow = true;
      child.receiveShadow = true;
      const geom = child.geometry;
      if (geom) {
        const pos = geom.attributes.position;
        if (pos) verts += pos.count;
        tris += geom.index ? geom.index.count / 3 : (pos ? pos.count / 3 : 0);
      }
      const mats = Array.isArray(child.material) ? child.material : [child.material];
      mats.forEach((m) => {
        if (m) {
          m.wireframe = wireframeEnabled;
          materialsMap.set(m.uuid, m);
        }
      });
    }
  });

  const size = frameObject(root);
  statTris.textContent = Math.round(tris).toLocaleString();
  statVerts.textContent = verts.toLocaleString();
  statMeshes.textContent = `${meshes} / ${materialsMap.size} mats`;
  statSize.textContent = fileBytes ? `${(fileBytes / 1024).toFixed(1)} KB` : 'Custom';
  statDims.textContent = `${size.x.toFixed(1)} × ${size.y.toFixed(1)} × ${size.z.toFixed(1)} m`;

  const activeLabel = document.querySelector('#model-pills .pill.active')?.textContent || '';
  const isHeroHighPoly = currentRoot && (
    activeLabel.includes('AK-74') ||
    activeLabel.includes('SCAR') ||
    activeLabel.includes('UMP') ||
    activeLabel.includes('Crimson GR') ||
    activeLabel.includes('Jupiter') ||
    activeLabel.includes('Splendor')
  );
  const pass = tris <= 15000;
  statBudget.className = `badge ${pass || isHeroHighPoly ? 'ok' : 'warn'}`;
  statBudget.textContent = pass
    ? 'ANDROID PASS (<15k tris)'
    : (isHeroHighPoly ? 'UE5 HERO HIGH-POLY' : 'HIGH POLY (LOD needed)');

  matListEl.innerHTML = '';
  materialsMap.forEach((m) => {
    const colHex = m.color ? `#${m.color.getHexString()}` : '#888888';
    const hasMap = m.map ? 'Albedo Tex' : 'Color Factor';
    const hasNrm = m.normalMap ? 'Normal Map ✓' : 'No Normal Map';
    const metal = m.metalness !== undefined ? m.metalness.toFixed(2) : '-';
    const rough = m.roughness !== undefined ? m.roughness.toFixed(2) : '-';

    const div = document.createElement('div');
    div.className = 'mat-item';
    div.innerHTML = `
      <div class="mat-head">
        <span class="swatch" style="background:${colHex}"></span>
        <span>${m.name || 'Unnamed PBR'}</span>
      </div>
      <div style="color:var(--muted)">
        ${hasMap} · ${hasNrm}<br/>
        Metallic: <b>${metal}</b> · Roughness: <b>${rough}</b>
      </div>
    `;
    matListEl.appendChild(div);
  });
}

async function loadGlbModel(path, label, pillBtn = null) {
  currentMode = 'models';
  statusChip.textContent = `Loading ${label}...`;
  document.querySelectorAll('#model-pills .pill').forEach((b) => b.classList.remove('active'));
  if (pillBtn) pillBtn.classList.add('active');

  try {
    const resp = await fetch(path);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const buf = await resp.arrayBuffer();
    loader.parse(buf, '', (gltf) => {
      clearCurrentObject();
      currentRoot = gltf.scene;
      scene.add(currentRoot);
      auditModel(currentRoot, buf.byteLength);
      statusChip.textContent = `Inspecting ${label}`;
    }, (err) => {
      statusChip.textContent = `GLB parse error: ${err.message || err}`;
    });
  } catch (err) {
    statusChip.textContent = `Load failed: ${err.message}`;
  }
}

function loadTexturePreview(setInfo, pillBtn = null) {
  currentMode = 'textures';
  statusChip.textContent = `Previewing PBR Set: ${setInfo.label}`;
  document.querySelectorAll('#texture-pills .pill').forEach((b) => b.classList.remove('active'));
  if (pillBtn) pillBtn.classList.add('active');

  clearCurrentObject();
  const repeat = parseFloat(document.getElementById('tex-repeat').value);
  const nrmScale = parseFloat(document.getElementById('tex-normal-scale').value);

  const loadTex = (url, srgb = false) => {
    if (!url) return null;
    const t = texLoader.load(url);
    t.wrapS = THREE.RepeatWrapping;
    t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat, repeat);
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };

  const albedo = loadTex(setInfo.albedo, true);
  const normal = loadTex(setInfo.normal, false);
  const rough = loadTex(setInfo.roughness, false);
  const ao = loadTex(setInfo.ao, false);

  const mat = new THREE.MeshStandardMaterial({
    map: albedo,
    normalMap: normal,
    normalScale: new THREE.Vector2(nrmScale, nrmScale),
    roughnessMap: rough,
    roughness: setInfo.isOrm ? 1.0 : 0.9,
    metalnessMap: setInfo.isOrm ? rough : null,
    metalness: setInfo.metalness,
    aoMap: ao,
    wireframe: wireframeEnabled
  });

  const group = new THREE.Group();
  const sphere = new THREE.Mesh(new THREE.SphereGeometry(1.3, 48, 32), mat);
  sphere.position.set(-1.6, 1.4, 0);
  const cube = new THREE.Mesh(new THREE.BoxGeometry(2.2, 2.2, 2.2), mat);
  cube.position.set(1.6, 1.1, 0);
  group.add(sphere, cube);
  currentRoot = group;
  scene.add(currentRoot);
  frameObject(currentRoot);

  const slots = [
    ['Albedo', setInfo.albedo],
    ['Normal', setInfo.normal],
    [setInfo.isOrm ? 'ORM (AO/R/M)' : 'Roughness', setInfo.roughness],
    ['AO', setInfo.ao]
  ];
  texGridEl.innerHTML = slots
    .filter(([, url]) => Boolean(url))
    .map(([title, url]) => `
      <div class="tex-slot">
        <img src="${url}" alt="${title}" />
        <span>${title}</span>
      </div>
    `)
    .join('');
}

// Build pills
MODELS.forEach((m, idx) => {
  const btn = document.createElement('button');
  btn.className = 'pill' + (idx === 0 ? ' active' : '');
  btn.textContent = m.label;
  btn.addEventListener('click', () => loadGlbModel(m.path, m.label, btn));
  modelPillsEl.appendChild(btn);
});

let activeTexSet = TEXTURE_SETS[0];
TEXTURE_SETS.forEach((t, idx) => {
  const btn = document.createElement('button');
  btn.className = 'pill' + (idx === 0 ? ' active' : '');
  btn.textContent = t.label;
  btn.addEventListener('click', () => {
    activeTexSet = t;
    loadTexturePreview(t, btn);
  });
  texPillsEl.appendChild(btn);
});

// Tab switching
document.getElementById('tab-models').addEventListener('click', (e) => {
  e.target.classList.add('active');
  document.getElementById('tab-textures').classList.remove('active');
  modelPillsEl.classList.remove('hidden');
  texPillsEl.classList.add('hidden');
  modelCardEl.classList.remove('hidden');
  texCardEl.classList.add('hidden');
  texControlsEl.classList.add('hidden');
  const firstBtn = modelPillsEl.querySelector('.pill');
  loadGlbModel(MODELS[0].path, MODELS[0].label, firstBtn);
});

document.getElementById('tab-textures').addEventListener('click', (e) => {
  e.target.classList.add('active');
  document.getElementById('tab-models').classList.remove('active');
  texPillsEl.classList.remove('hidden');
  modelPillsEl.classList.add('hidden');
  texCardEl.classList.remove('hidden');
  modelCardEl.classList.add('hidden');
  texControlsEl.classList.remove('hidden');
  const firstBtn = texPillsEl.querySelector('.pill');
  activeTexSet = TEXTURE_SETS[0];
  loadTexturePreview(activeTexSet, firstBtn);
});

// Controls
document.getElementById('sun-azimuth').addEventListener('input', (e) => {
  const rad = THREE.MathUtils.degToRad(parseFloat(e.target.value));
  sunLight.position.set(Math.cos(rad) * 16, 14, Math.sin(rad) * 16);
});

document.getElementById('exposure').addEventListener('input', (e) => {
  renderer.toneMappingExposure = parseFloat(e.target.value);
});

document.getElementById('tex-repeat').addEventListener('input', () => {
  if (currentMode === 'textures') loadTexturePreview(activeTexSet);
});
document.getElementById('tex-normal-scale').addEventListener('input', () => {
  if (currentMode === 'textures') loadTexturePreview(activeTexSet);
});

document.getElementById('toggle-wire').addEventListener('change', (e) => {
  wireframeEnabled = e.target.checked;
  if (currentRoot) {
    currentRoot.traverse((c) => {
      if (c.isMesh && c.material) {
        const mats = Array.isArray(c.material) ? c.material : [c.material];
        mats.forEach((m) => { m.wireframe = wireframeEnabled; });
      }
    });
  }
});

document.getElementById('toggle-bbox').addEventListener('change', (e) => {
  if (bboxHelper) {
    scene.remove(bboxHelper);
    bboxHelper = null;
  }
  if (e.target.checked && currentRoot) {
    const box = new THREE.Box3().setFromObject(currentRoot);
    bboxHelper = new THREE.Box3Helper(box, 0xff8a2b);
    scene.add(bboxHelper);
  }
});

document.getElementById('toggle-rotate').addEventListener('change', (e) => {
  autoRotateEnabled = e.target.checked;
});

document.getElementById('toggle-grid').addEventListener('change', (e) => {
  gridHelper.visible = e.target.checked;
});

document.getElementById('btn-reset-cam').addEventListener('click', () => {
  if (currentRoot) frameObject(currentRoot);
});

// Local .glb upload for instant Blender APK export verification
document.getElementById('glb-upload').addEventListener('change', (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    const buf = reader.result;
    loader.parse(buf, '', (gltf) => {
      clearCurrentObject();
      currentRoot = gltf.scene;
      scene.add(currentRoot);
      auditModel(currentRoot, buf.byteLength);
      statusChip.textContent = `Custom GLB: ${file.name}`;
    }, (err) => {
      statusChip.textContent = `Invalid GLB: ${err.message || err}`;
    });
  };
  reader.readAsArrayBuffer(file);
});

// Boot with Sedan PBR model
loadGlbModel(MODELS[0].path, MODELS[0].label, modelPillsEl.querySelector('.pill'));

function animate() {
  requestAnimationFrame(animate);
  if (autoRotateEnabled && currentRoot) {
    currentRoot.rotation.y += 0.004;
  }
  controls.update();
  renderer.render(scene, camera);
}
animate();
