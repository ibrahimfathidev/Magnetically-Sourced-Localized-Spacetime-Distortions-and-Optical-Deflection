import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const $ = (id) => document.getElementById(id);
const mount = $('sceneMount');
const fallback = $('webglFallback');

const params = {
  speedRatio: 1.25,
  strength: 0.78,
  impact: 0.42,
  threshold: 0.24,
  fieldIntensity: 0.70,
  showField: true,
  showGrid: true,
  showPulse: true,
};

const MODEL = {
  pulseStartX: -3.6,
  interactionX: 9.15,
  pulseEndX: 12.5,
  receiverX: 9.55,
  laserStartX: 7.55,
  laserEndX: 11.55,
  laserY: 0.04,
  responseSigma: 0.62,
  pulseTravelScale: 2.30,
};

let renderer, scene, camera, controls, clock;
let pulseGroup, fieldGroup, gridHelper, laserGroup, detectorDot, detectorHalo;
let pulseActive = false;
let paused = false;
let eventTriggered = false;
let decodePending = false;
let pulseX = MODEL.pulseStartX;
let simTime = 0;
let deflectionResponse = 0;
let deflectionVisual = 0;
let decodedBit = null;
let lastTracePush = 0;
let traceValues = Array(80).fill(0);
let hitFlash, hitLight;
let animationFrameId = 0;
let scientificOverlayGroup = null;

function setText(id, value) { const el = $(id); if (el) el.textContent = value; }

function makeGlowSprite(color = '#67d8ee') {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 128;
  const ctx = canvas.getContext('2d');
  const g = ctx.createRadialGradient(64, 64, 2, 64, 64, 62);
  g.addColorStop(0, color);
  const match = color.match(/rgba?\((\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
  const midColor = match ? `rgba(${match[1]}, ${match[2]}, ${match[3]}, 0.72)` : color;
  g.addColorStop(0.18, midColor);
  g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  const texture = new THREE.CanvasTexture(canvas);
  const material = new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  return new THREE.Sprite(material);
}

function textSprite(text, color = '#c3e5f1') {
  const canvas = document.createElement('canvas');
  canvas.width = 640;
  canvas.height = 160;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = 'rgba(5, 15, 27, 0.78)';
  roundRect(ctx, 8, 12, 624, 136, 22);
  ctx.fill();
  ctx.strokeStyle = 'rgba(117, 177, 211, 0.38)';
  ctx.lineWidth = 2;
  roundRect(ctx, 8, 12, 624, 136, 22);
  ctx.stroke();
  ctx.fillStyle = color;
  ctx.font = '600 38px Manrope, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, 320, 81);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false }));
  sprite.scale.set(2.9, 0.72, 1);
  return sprite;
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function initScene() {
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  } catch (error) {
    fallback.hidden = false;
    console.error('WebGL initialization failed:', error);
    return false;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.8));
  renderer.setSize(mount.clientWidth, mount.clientHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  mount.appendChild(renderer.domElement);

  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x07111f);
  scene.fog = new THREE.Fog(0x07111f, 20, 47);

  camera = new THREE.PerspectiveCamera(42, mount.clientWidth / mount.clientHeight, 0.1, 120);
  camera.position.set(3.1, 10.2, 22.5);
  camera.lookAt(1.2, 0.05, 0);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.055;
  controls.target.set(1.1, 0.1, 0);
  controls.minDistance = 11;
  controls.maxDistance = 38;
  controls.maxPolarAngle = Math.PI * 0.48;

  clock = new THREE.Clock();
  addLighting();
  addEnvironment();
  addTransmitter();
  addFieldLines();
  addReceiver();
  addMetricProfile();
  addLaser();
  addStars();
  addLabels();
  addTrace();

  window.addEventListener('resize', onResize);
  animate();
  return true;
}

function addLighting() {
  scene.add(new THREE.HemisphereLight(0x9fc7eb, 0x0a1220, 1.45));
  const key = new THREE.DirectionalLight(0xb8e8ff, 2.1);
  key.position.set(-5, 9, 9);
  scene.add(key);
  const violet = new THREE.PointLight(0x8d70ff, 18, 17, 2);
  violet.position.set(1.4, 2.2, -3.2);
  scene.add(violet);
  const teal = new THREE.PointLight(0x33bcd4, 15, 12, 2);
  teal.position.set(-7, 1.5, 2.5);
  scene.add(teal);
  hitLight = new THREE.PointLight(0x69edc0, 0, 5, 2);
  hitLight.position.set(MODEL.interactionX, 0, 0);
  scene.add(hitLight);
}

function addEnvironment() {
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(42, 18),
    new THREE.MeshBasicMaterial({ color: 0x081525, transparent: true, opacity: 0.7 })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(1.2, -2.15, 0);
  scene.add(floor);

  gridHelper = new THREE.GridHelper(36, 72, 0x34516e, 0x1a3048);
  gridHelper.position.set(1.2, -2.13, 0);
  gridHelper.material.transparent = true;
  gridHelper.material.opacity = 0.35;
  scene.add(gridHelper);

  const axisPoints = [new THREE.Vector3(-10.2, -2.10, 0), new THREE.Vector3(13.1, -2.10, 0)];
  const axisGeo = new THREE.BufferGeometry().setFromPoints(axisPoints);
  const axis = new THREE.Line(axisGeo, new THREE.LineBasicMaterial({ color: 0x57728f, transparent: true, opacity: 0.5 }));
  scene.add(axis);

  // Small reference ticks along the schematic propagation axis.
  const tickMat = new THREE.LineBasicMaterial({ color: 0x49627e, transparent: true, opacity: 0.45 });
  for (let x = -9; x <= 12; x += 1.5) {
    const geo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(x, -2.10, -0.12),
      new THREE.Vector3(x, -2.10, 0.12),
    ]);
    scene.add(new THREE.Line(geo, tickMat));
  }
}

function addTransmitter() {
  const tx = new THREE.Group();
  tx.position.set(-7.0, -0.15, 0);
  scene.add(tx);

  const baseMat = new THREE.MeshStandardMaterial({ color: 0x142b40, metalness: 0.7, roughness: 0.34 });
  const base = new THREE.Mesh(new THREE.CylinderGeometry(1.28, 1.38, 0.22, 48), baseMat);
  base.rotation.z = Math.PI / 2;
  base.position.y = -0.15;
  tx.add(base);

  const coilMat = new THREE.MeshStandardMaterial({ color: 0x3cacc5, emissive: 0x176178, emissiveIntensity: 0.65, metalness: 0.72, roughness: 0.24 });
  for (let i = 0; i < 13; i++) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.88, 0.045, 10, 64), coilMat);
    ring.rotation.y = Math.PI / 2;
    ring.position.x = -0.92 + i * 0.153;
    tx.add(ring);
  }

  const core = new THREE.Mesh(
    new THREE.CylinderGeometry(0.12, 0.12, 2.15, 32),
    new THREE.MeshStandardMaterial({ color: 0x3b617d, metalness: 0.8, roughness: 0.3, emissive: 0x143e54, emissiveIntensity: 0.55 })
  );
  core.rotation.z = Math.PI / 2;
  tx.add(core);

  const capMat = new THREE.MeshStandardMaterial({ color: 0x1b3950, metalness: 0.65, roughness: 0.3 });
  [-1.18, 1.18].forEach((x) => {
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 1.05, 0.12, 48), capMat);
    cap.rotation.z = Math.PI / 2;
    cap.position.x = x;
    tx.add(cap);
  });

  const glow = makeGlowSprite('rgba(55, 206, 230, 1)');
  glow.position.set(-7, 0.1, 0);
  glow.scale.set(5.2, 5.2, 1);
  scene.add(glow);
  glow.material.opacity = 0.12;
  tx.userData.coilMaterial = coilMat;
  tx.userData.glow = glow;
  scene.userData.transmitter = tx;
}

function addFieldLines() {
  fieldGroup = new THREE.Group();
  const lineMaterial = new THREE.MeshBasicMaterial({ color: 0x56d8ee, transparent: true, opacity: 0.50, blending: THREE.AdditiveBlending });
  const coreMaterial = new THREE.MeshBasicMaterial({ color: 0x9beaff, transparent: true, opacity: 0.62 });

  // Axial lines through the schematic coil.
  for (let i = 0; i < 7; i++) {
    const y = -0.54 + i * 0.18;
    const z = 0.0;
    const points = [new THREE.Vector3(-9.25, y, z), new THREE.Vector3(-8.4, y, z), new THREE.Vector3(-7.0, y, z), new THREE.Vector3(-5.6, y, z), new THREE.Vector3(-4.75, y, z)];
    const curve = new THREE.CatmullRomCurve3(points);
    fieldGroup.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 36, 0.012, 5, false), coreMaterial));
  }

  // Schematic return loops around the solenoid axis.
  for (let i = 0; i < 8; i++) {
    const phi = (i / 8) * Math.PI * 2;
    const points = [];
    for (let j = 0; j <= 80; j++) {
      const t = (j / 80) * Math.PI * 2;
      const x = -7.0 + 2.65 * Math.cos(t);
      const r = 0.88 + 0.95 * Math.sin(t);
      const y = r * Math.cos(phi);
      const z = r * Math.sin(phi);
      points.push(new THREE.Vector3(x, y, z));
    }
    const curve = new THREE.CatmullRomCurve3(points);
    fieldGroup.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 90, 0.009, 4, false), lineMaterial));
  }

  // Arrow-like markers on the axial direction (schematic, not a solved field plot).
  const arrowMat = new THREE.MeshBasicMaterial({ color: 0x9beaff, transparent: true, opacity: 0.72 });
  for (let i = 0; i < 4; i++) {
    const arrow = new THREE.Mesh(new THREE.ConeGeometry(0.075, 0.26, 12), arrowMat);
    arrow.rotation.z = -Math.PI / 2;
    arrow.position.set(-8.1 + i * 0.72, 0.02, 0);
    fieldGroup.add(arrow);
  }
  scene.add(fieldGroup);
}

function addReceiver() {
  const rx = new THREE.Group();
  rx.position.set(MODEL.receiverX, 0.0, 0);
  scene.add(rx);

  const boxGeo = new THREE.BoxGeometry(4.85, 3.25, 3.0);
  const boxMat = new THREE.MeshBasicMaterial({ color: 0x64e7b0, transparent: true, opacity: 0.035, side: THREE.DoubleSide, depthWrite: false });
  const volume = new THREE.Mesh(boxGeo, boxMat);
  rx.add(volume);
  const edges = new THREE.LineSegments(new THREE.EdgesGeometry(boxGeo), new THREE.LineBasicMaterial({ color: 0x5ad5ae, transparent: true, opacity: 0.36 }));
  rx.add(edges);

  // Receiver base and optical bench.
  const bench = new THREE.Mesh(new THREE.BoxGeometry(4.55, 0.12, 2.65), new THREE.MeshStandardMaterial({ color: 0x193349, metalness: 0.42, roughness: 0.45 }));
  bench.position.y = -1.55;
  rx.add(bench);

  const leftWall = new THREE.Mesh(new THREE.BoxGeometry(0.09, 2.7, 2.7), new THREE.MeshBasicMaterial({ color: 0x4b9e9b, transparent: true, opacity: 0.18 }));
  leftWall.position.x = -2.32;
  rx.add(leftWall);
  const rightWall = new THREE.Mesh(new THREE.BoxGeometry(0.09, 2.7, 2.7), new THREE.MeshBasicMaterial({ color: 0x4b9e9b, transparent: true, opacity: 0.18 }));
  rightWall.position.x = 2.32;
  rx.add(rightWall);

  const source = new THREE.Mesh(new THREE.SphereGeometry(0.18, 24, 16), new THREE.MeshStandardMaterial({ color: 0x7deaff, emissive: 0x2b9db7, emissiveIntensity: 2.2 }));
  source.position.set(-2.12, MODEL.laserY, 0);
  rx.add(source);
  const sourceGlow = makeGlowSprite('rgba(84, 219, 255, 1)');
  sourceGlow.position.copy(source.position);
  sourceGlow.scale.set(1.2, 1.2, 1);
  rx.add(sourceGlow);

  // Detector plane, with a center crosshair and a movable readout spot.
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(1.05, 1.25), new THREE.MeshBasicMaterial({ color: 0x102b3d, transparent: true, opacity: 0.88, side: THREE.DoubleSide }));
  screen.rotation.y = Math.PI / 2;
  screen.position.set(2.12, 0.0, 0);
  rx.add(screen);
  const screenFrame = new THREE.Mesh(new THREE.TorusGeometry(0.68, 0.025, 8, 64), new THREE.MeshBasicMaterial({ color: 0x64e7b0, transparent: true, opacity: 0.72 }));
  screenFrame.rotation.y = Math.PI / 2;
  screenFrame.position.set(2.14, 0, 0);
  rx.add(screenFrame);

  const crossMat = new THREE.LineBasicMaterial({ color: 0x8eb3c6, transparent: true, opacity: 0.48 });
  const crossLines = [
    [[2.15, 0, -0.48], [2.15, 0, 0.48]],
    [[2.15, -0.58, 0], [2.15, 0.58, 0]],
  ];
  crossLines.forEach((points) => {
    const geo = new THREE.BufferGeometry().setFromPoints(points.map((p) => new THREE.Vector3(...p)));
    rx.add(new THREE.Line(geo, crossMat));
  });

  detectorDot = new THREE.Mesh(new THREE.SphereGeometry(0.075, 20, 14), new THREE.MeshBasicMaterial({ color: 0x72e9b5 }));
  detectorDot.position.set(2.18, 0, 0);
  rx.add(detectorDot);
  detectorHalo = makeGlowSprite('rgba(102, 236, 183, 1)');
  detectorHalo.position.copy(detectorDot.position);
  detectorHalo.scale.set(0.85, 0.85, 1);
  rx.add(detectorHalo);

  const label = textSprite('LASER INTERFEROMETRY / RECEIVER', '#a8f0d6');
  label.position.set(0, 1.92, 0);
  label.scale.set(3.45, 0.62, 1);
  rx.add(label);

  scene.userData.receiver = rx;
}

function addMetricProfile() {
  pulseGroup = new THREE.Group();
  pulseGroup.position.set(MODEL.pulseStartX, 0.42, 0);
  pulseGroup.visible = false;
  scene.add(pulseGroup);

  const shell = new THREE.Mesh(
    new THREE.SphereGeometry(1, 64, 40),
    new THREE.MeshBasicMaterial({ color: 0xaa83ff, transparent: true, opacity: 0.12, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })
  );
  shell.scale.set(0.28, 1.36, 1.10);
  pulseGroup.add(shell);

  const wire = new THREE.Mesh(
    new THREE.SphereGeometry(1.015, 40, 28),
    new THREE.MeshBasicMaterial({ color: 0xc4a8ff, wireframe: true, transparent: true, opacity: 0.52, depthWrite: false })
  );
  wire.scale.set(0.30, 1.39, 1.13);
  pulseGroup.add(wire);

  const ringMat = new THREE.MeshBasicMaterial({ color: 0x9e7bff, transparent: true, opacity: 0.50, blending: THREE.AdditiveBlending });
  for (const x of [-0.21, 0, 0.21]) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(1.02, 0.018, 8, 72), ringMat);
    ring.rotation.y = Math.PI / 2;
    ring.position.x = x;
    ring.scale.set(1, 1.14, 0.93);
    pulseGroup.add(ring);
  }

  const core = new THREE.Mesh(new THREE.SphereGeometry(0.22, 24, 16), new THREE.MeshBasicMaterial({ color: 0xd6c5ff, transparent: true, opacity: 0.36 }));
  core.scale.set(0.55, 2.2, 1.8);
  pulseGroup.add(core);

  const halo = makeGlowSprite('rgba(167, 129, 255, 1)');
  halo.scale.set(5.2, 5.2, 1);
  halo.position.set(0, 0, -0.1);
  pulseGroup.add(halo);
  pulseGroup.userData.shell = shell;
  pulseGroup.userData.wire = wire;
  pulseGroup.userData.rings = pulseGroup.children.filter((child) => child.geometry?.type === 'TorusGeometry');
}

function addLaser() {
  laserGroup = new THREE.Group();
  scene.add(laserGroup);
  const src = new THREE.Vector3(MODEL.laserStartX, MODEL.laserY, 0);
  const end = new THREE.Vector3(MODEL.laserEndX, MODEL.laserY, 0);
  const straight = new THREE.LineCurve3(src, end);
  const beam = new THREE.Mesh(new THREE.TubeGeometry(straight, 64, 0.023, 8, false), new THREE.MeshBasicMaterial({ color: 0x54d8f5, transparent: true, opacity: 0.95, blending: THREE.AdditiveBlending }));
  laserGroup.add(beam);

  const pathGlow = new THREE.Mesh(new THREE.TubeGeometry(straight, 64, 0.075, 8, false), new THREE.MeshBasicMaterial({ color: 0x238db7, transparent: true, opacity: 0.15, blending: THREE.AdditiveBlending, depthWrite: false }));
  laserGroup.add(pathGlow);
  laserGroup.userData.mainBeam = beam;
  laserGroup.userData.pathGlow = pathGlow;
  updateLaserBeam(0);
}

function addStars() {
  const positions = [];
  for (let i = 0; i < 260; i++) {
    positions.push((Math.random() - 0.5) * 42, Math.random() * 15 - 0.5, (Math.random() - 0.5) * 25 - 7);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  const stars = new THREE.Points(geo, new THREE.PointsMaterial({ color: 0x8bb4d4, size: 0.035, transparent: true, opacity: 0.45, sizeAttenuation: true }));
  scene.add(stars);
}

function addLabels() {
  const txLabel = textSprite('TX  /  MAGNETIC SOURCE', '#83dfee');
  txLabel.position.set(-7, 2.0, 0);
  scene.add(txLabel);
  const rxLabel = textSprite('RX  /  OPTICAL DETECTOR', '#9ce9c9');
  rxLabel.position.set(9.55, 2.5, 0);
  scene.add(rxLabel);
  const pulseLabel = textSprite('MOVING METRIC PROFILE', '#d1c0ff');
  pulseLabel.scale.set(2.7, 0.62, 1);
  pulseLabel.position.set(0, 1.92, 0);
  pulseGroup.add(pulseLabel);
  pulseGroup.userData.label = pulseLabel;
  pulseLabel.visible = true;
}

function updateLaserBeam(response) {
  const signed = Math.sign(params.impact || 1);
  const yDeflection = Math.max(-0.85, Math.min(0.85, signed * response * 0.95));
  deflectionVisual = yDeflection;
  const p0 = new THREE.Vector3(MODEL.laserStartX, MODEL.laserY, 0);
  const p1 = new THREE.Vector3(8.55, MODEL.laserY, 0);
  const p2 = new THREE.Vector3(9.28, MODEL.laserY + yDeflection * 0.30, 0);
  const p3 = new THREE.Vector3(MODEL.laserEndX, MODEL.laserY + yDeflection, 0);
  const curve = new THREE.CatmullRomCurve3([p0, p1, p2, p3]);

  [laserGroup.userData.mainBeam, laserGroup.userData.pathGlow].forEach((mesh, index) => {
    mesh.geometry.dispose();
    mesh.geometry = new THREE.TubeGeometry(curve, 72, index === 0 ? 0.023 : 0.075, 8, false);
  });
  detectorDot.position.y = yDeflection;
  detectorHalo.position.y = yDeflection;
}

function resetPulse(keepBit = false) {
  pulseActive = false;
  eventTriggered = false;
  decodePending = false;
  pulseX = MODEL.pulseStartX;
  pulseGroup.visible = false;
  pulseGroup.position.set(pulseX, params.impact, 0);
  if (pulseGroup.userData.label) pulseGroup.userData.label.visible = false;
  deflectionResponse = 0;
  updateLaserBeam(0);
  hitLight.intensity = 0;
  if (!keepBit) {
    decodedBit = null;
    updateDecode(null, 'NO TRANSMISSION');
    setTimeline('READY · WAITING FOR TRANSMISSION', 'ready');
    setText('readoutNote', 'Waiting for a transmission event. Send 1 to launch a pulse, or Send 0 for the idealized baseline state.');
  }
  setText('pulsePosition', '—');
  updateTelemetry();
}

function sendOne() {
  resetPulse(true);
  decodedBit = null;
  updateDecode(null, 'PULSE DISPATCHED');
  pulseActive = true;
  pulseX = MODEL.pulseStartX;
  pulseGroup.position.set(pulseX, params.impact, 0);
  pulseGroup.visible = params.showPulse;
  if (pulseGroup.userData.label) pulseGroup.userData.label.visible = true;
  eventTriggered = false;
  decodePending = false;
  setTimeline('PULSE IN TRANSIT · MOVING PROFILE', 'active');
  setText('readoutNote', 'A localized metric-profile envelope is moving toward the receiver. The crossing response is illustrative, not derived from field equations.');
  setText('systemStatus', 'PULSE IN TRANSIT');
  updateTelemetry();
}

function sendZero() {
  resetPulse(true);
  decodedBit = 0;
  updateDecode(0, 'IDEALIZED BASELINE · NO PULSE');
  setTimeline('BIT 0 · BASELINE STATE', 'ready');
  setText('detectorState', 'NO DEFLECTION');
  setText('readoutNote', 'Idealized bit 0: no metric pulse is sent, so the visualization keeps the laser path straight. A real detector would need framing and error checks to distinguish 0 from a missed pulse.');
  setText('systemStatus', 'BASELINE STATE');
  pushTrace(0);
  updateTelemetry();
}

function calculateIllustrativeResponse() {
  const b = Math.abs(params.impact);
  const sigma = MODEL.responseSigma;
  // Dimensionless toy response, normalized to peak at b = sigma.
  // It is deliberately not presented as a GR prediction.
  const shape = (b / sigma) * Math.exp(0.5 - 0.5 * (b / sigma) ** 2);
  return Math.max(0, Math.min(1, params.strength * 0.92 * shape));
}

function onMetricInteraction() {
  eventTriggered = true;
  const response = calculateIllustrativeResponse();
  deflectionResponse = response;
  updateLaserBeam(response);
  hitLight.intensity = 22;
  setTimeout(() => { if (hitLight) hitLight.intensity = 3; }, 650);
  const detected = response >= params.threshold;
  decodePending = true;
  decodedBit = detected ? 1 : 0;
  updateDecode(decodedBit, detected ? 'DEFLECTION ABOVE THRESHOLD' : 'BELOW DETECTION THRESHOLD');
  setTimeline(detected ? 'OPTICAL INTERACTION · DEFLECTION DETECTED' : 'OPTICAL INTERACTION · BELOW THRESHOLD', detected ? 'hit' : 'active');
  setText('detectorState', detected ? 'SIGNAL DETECTED' : 'BELOW THRESHOLD');
  setText('readoutNote', detected
    ? 'The illustrative response exceeds the selected detector threshold. The UI decodes this event as bit 1; no physical deflection value is predicted.'
    : 'The illustrative response is below the selected threshold. The UI decodes this event as bit 0, although a real system must distinguish a true zero from a missed or noisy pulse.');
  setText('systemStatus', detected ? 'DETECTION EVENT' : 'SUB-THRESHOLD EVENT');
  pushTrace(response);
  updateTelemetry();
}

function updateDecode(bit, caption) {
  const card = $('decodeCard');
  card.classList.remove('detected', 'zero');
  if (bit === 1) card.classList.add('detected');
  if (bit === 0) card.classList.add('zero');
  setText('decodedBit', bit === null ? '—' : String(bit));
  setText('decodeCaption', caption);
}

function setTimeline(text, state = 'ready') {
  setText('timelineText', text);
  const dot = $('timelineDot');
  dot.className = `timeline-dot ${state}`;
}

function updateTelemetry() {
  setText('speedReadout', params.speedRatio.toFixed(2));
  setText('deflectionReadout', deflectionResponse.toFixed(3));
  setText('thresholdReadout', params.threshold.toFixed(3));
  setText('impactReadout', params.impact.toFixed(2));
  $('meterFill').style.width = `${Math.max(0, Math.min(1, deflectionResponse)) * 100}%`;
  $('meterThreshold').style.left = `${params.threshold * 100}%`;
  if (pulseActive) setText('pulsePosition', pulseX.toFixed(2));
  else if (!eventTriggered) setText('pulsePosition', '—');
  drawTrace();
}

function pushTrace(value) {
  traceValues.push(Math.max(0, Math.min(1, value)));
  if (traceValues.length > 80) traceValues.shift();
  drawTrace();
}

function addTrace() {
  drawTrace();
}

function drawTrace() {
  const canvas = $('traceCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  ctx.strokeStyle = 'rgba(104, 131, 161, .20)';
  ctx.lineWidth = 1;
  for (let i = 1; i <= 3; i++) {
    const y = (h / 4) * i;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
  }
  const thresholdY = h - params.threshold * (h - 12) - 6;
  ctx.setLineDash([5, 5]);
  ctx.strokeStyle = 'rgba(255, 203, 117, .7)';
  ctx.beginPath(); ctx.moveTo(0, thresholdY); ctx.lineTo(w, thresholdY); ctx.stroke();
  ctx.setLineDash([]);

  ctx.beginPath();
  traceValues.forEach((v, i) => {
    const x = (i / (traceValues.length - 1)) * w;
    const y = h - 6 - v * (h - 12);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.lineWidth = 2;
  ctx.strokeStyle = '#69d9e8';
  ctx.shadowBlur = 8;
  ctx.shadowColor = 'rgba(105,217,232,.45)';
  ctx.stroke();
  ctx.shadowBlur = 0;
}

function updateParamsFromInputs() {
  params.speedRatio = Number($('speedSlider').value);
  params.strength = Number($('strengthSlider').value);
  params.impact = Number($('impactSlider').value);
  params.threshold = Number($('thresholdSlider').value);
  params.fieldIntensity = Number($('fieldSlider').value);
  params.showField = $('fieldToggle').checked;
  params.showGrid = $('gridToggle').checked;
  params.showPulse = $('pulseToggle').checked;

  setText('speedValue', `${params.speedRatio.toFixed(2)} c`);
  setText('strengthValue', params.strength.toFixed(2));
  setText('impactValue', params.impact.toFixed(2));
  setText('thresholdValue', params.threshold.toFixed(2));
  setText('fieldValue', params.fieldIntensity.toFixed(2));

  if (fieldGroup) {
    fieldGroup.visible = params.showField;
    fieldGroup.traverse((obj) => {
      if (obj.material) {
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        mats.forEach((mat) => { if ('opacity' in mat) mat.opacity = (mat.userData.baseOpacity ?? 0.55) * params.fieldIntensity; });
      }
    });
  }
  const txVisual = scene?.userData?.transmitter;
  if (txVisual?.userData?.coilMaterial) {
    txVisual.userData.coilMaterial.emissiveIntensity = 0.22 + params.fieldIntensity * 1.15;
  }
  if (txVisual?.userData?.glow) {
    txVisual.userData.glow.material.opacity = 0.035 + params.fieldIntensity * 0.14;
  }
  if (gridHelper) gridHelper.visible = params.showGrid;
  if (pulseGroup) pulseGroup.visible = pulseActive && params.showPulse;
  if (pulseGroup?.userData.label) pulseGroup.userData.label.visible = pulseActive && params.showPulse;
  if (pulseActive && eventTriggered) {
    deflectionResponse = calculateIllustrativeResponse();
    updateLaserBeam(deflectionResponse);
    decodedBit = deflectionResponse >= params.threshold ? 1 : 0;
    updateDecode(decodedBit, decodedBit ? 'DEFLECTION ABOVE THRESHOLD' : 'BELOW DETECTION THRESHOLD');
  }
  updateTelemetry();
}

function bindControls() {
  $('sendOne').addEventListener('click', sendOne);
  $('sendZero').addEventListener('click', sendZero);
  $('pauseBtn').addEventListener('click', () => {
    paused = !paused;
    $('pauseBtn').innerHTML = paused ? '▶ <span>Resume</span>' : 'Ⅱ <span>Pause</span>';
    setText('systemStatus', paused ? 'SIMULATION PAUSED' : (pulseActive ? 'PULSE IN TRANSIT' : 'SYSTEM READY'));
  });
  $('resetBtn').addEventListener('click', () => {
    paused = false;
    $('pauseBtn').innerHTML = 'Ⅱ <span>Pause</span>';
    simTime = 0;
    resetPulse(false);
    setText('simTime', 't = 0.00 (visual units)');
    setText('systemStatus', 'SYSTEM READY');
    traceValues = Array(80).fill(0);
    drawTrace();
  });

  ['speedSlider', 'strengthSlider', 'impactSlider', 'thresholdSlider', 'fieldSlider', 'fieldToggle', 'gridToggle', 'pulseToggle'].forEach((id) => {
    $(id).addEventListener('input', updateParamsFromInputs);
    $(id).addEventListener('change', updateParamsFromInputs);
  });

  $('cameraBtn').addEventListener('click', resetCamera);
  $('snapshotBtn').addEventListener('click', saveSnapshot);
}

function resetCamera() {
  camera.position.set(3.1, 10.2, 22.5);
  controls.target.set(1.1, 0.1, 0);
  controls.update();
}

function saveSnapshot() {
  if (!renderer) return;
  renderer.render(scene, camera);
  const link = document.createElement('a');
  link.download = 'spacetime-lab-threejs-view.png';
  link.href = renderer.domElement.toDataURL('image/png');
  link.click();
}

function exportRunConfiguration() {
  const data = {
    project: 'Spacetime Lab — conceptual Three.js simulation',
    version: '0.1',
    timestamp: new Date().toISOString(),
    parameters: { ...params },
    currentState: {
      pulseActive,
      pulsePositionVisual: pulseX,
      illustrativeDeflectionResponseAU: deflectionResponse,
      decodedBit,
      simulationTimeVisualUnits: simTime,
    },
    modelDisclaimer: 'Visualization-only toy response. No Einstein-Maxwell solution, numerical relativity, physical Tesla calibration, detector noise model, or FTL causal solution is implemented.',
  };
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'spacetime-lab-run-config.json';
  link.click();
  URL.revokeObjectURL(url);
}

function animate() {
  animationFrameId = requestAnimationFrame(animate);
  const delta = Math.min(clock.getDelta(), 0.05);
  if (!paused) {
    simTime += delta;
    if (pulseActive) {
      pulseX += delta * MODEL.pulseTravelScale * params.speedRatio;
      pulseGroup.position.set(pulseX, params.impact * 0.55, 0);
      pulseGroup.rotation.x = Math.sin(simTime * 0.55) * 0.025;
      pulseGroup.rotation.z = Math.sin(simTime * 0.4) * 0.018;
      const pulseScale = 1 + 0.035 * Math.sin(simTime * 3.1);
      pulseGroup.userData.shell.scale.set(0.28, 1.36 * pulseScale, 1.10 * pulseScale);
      pulseGroup.userData.wire.scale.set(0.30, 1.39 * pulseScale, 1.13 * pulseScale);

      if (!eventTriggered && pulseX >= MODEL.interactionX) {
        onMetricInteraction();
      }
      if (pulseX >= MODEL.pulseEndX) {
        pulseActive = false;
        pulseGroup.visible = false;
        if (pulseGroup.userData.label) pulseGroup.userData.label.visible = false;
        setTimeline(decodedBit === 1 ? 'BIT 1 DECODED · EVENT COMPLETE' : 'EVENT COMPLETE · NO THRESHOLD CROSSING', decodedBit === 1 ? 'hit' : 'ready');
        setText('systemStatus', 'EVENT COMPLETE');
        setText('pulsePosition', pulseX.toFixed(2));
      }
      if (Math.floor(simTime * 10) !== lastTracePush) {
        lastTracePush = Math.floor(simTime * 10);
        if (!eventTriggered) pushTrace(0);
      }
    }
    if (hitLight.intensity > 0.1 && !eventTriggered) hitLight.intensity *= 0.94;
  }

  // Gentle idle movement in the source's glow, independent of physics.
  const tx = scene.userData.transmitter;
  if (tx?.userData.glow) tx.userData.glow.material.opacity = 0.08 + 0.035 * Math.sin(simTime * 1.7);

  setText('simTime', `t = ${simTime.toFixed(2)} (visual units)`);
  controls.update();
  renderer.render(scene, camera);
}

function onResize() {
  if (!renderer || !camera) return;
  const width = Math.max(1, mount.clientWidth);
  const height = Math.max(1, mount.clientHeight);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.8));
}

function applyScientificEngineData(data) {
  if (!scene || !data || !Array.isArray(data.visual_samples)) return;
  if (scientificOverlayGroup) {
    scene.remove(scientificOverlayGroup);
    scientificOverlayGroup.traverse((obj) => {
      obj.geometry?.dispose?.();
      if (obj.material) {
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        mats.forEach((mat) => mat.dispose?.());
      }
    });
  }

  scientificOverlayGroup = new THREE.Group();
  scientificOverlayGroup.name = 'Python scientific engine overlays';

  // These samples are generated by the SI-unit Python source model. Positions
  // are normalized only for the scene; point colors show relative B magnitude.
  const positions = [];
  const colors = [];
  for (const sample of data.visual_samples) {
    if (sample.b_relative < 0.06) continue;
    const x = MODEL.receiverX + sample.x_over_sigma * 0.44;
    const y = 0.08 + sample.y_over_sigma * 0.38;
    const z = sample.z_over_sigma * 0.38;
    positions.push(x, y, z);
    const level = Math.max(0, Math.min(1, sample.b_relative));
    const color = new THREE.Color().setHSL(0.53 - level * 0.15, 0.86, 0.34 + level * 0.30);
    colors.push(color.r, color.g, color.b);
  }
  const fieldGeo = new THREE.BufferGeometry();
  fieldGeo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  fieldGeo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  const fieldPoints = new THREE.Points(fieldGeo, new THREE.PointsMaterial({
    size: 0.075, vertexColors: true, transparent: true, opacity: 0.76,
    depthWrite: false, sizeAttenuation: true,
  }));
  fieldPoints.name = 'Computed magnetic field samples / normalized scene coordinates';
  scientificOverlayGroup.add(fieldPoints);

  // The physical angular change can be many orders below visible scene scale.
  // The line below is explicitly display-amplified; numeric output remains SI.
  const rayPoints = data.ray?.ray_points;
  const sigma = Number(data.parameters?.sigma_m || 1);
  if (Array.isArray(rayPoints) && rayPoints.length > 1) {
    const initialY = rayPoints[0].y_m;
    const finalY = rayPoints[rayPoints.length - 1].y_m;
    const deltaNorm = Math.abs((finalY - initialY) / sigma);
    const displayAmplification = deltaNorm > 0 ? Math.min(1e40, 0.16 / deltaNorm) : 1;
    const points = rayPoints.map((point) => new THREE.Vector3(
      MODEL.receiverX + (point.x_m / sigma) * 0.44,
      MODEL.laserY + (((point.y_m - initialY) / sigma) * 0.38 * displayAmplification),
      ((point.z_m || 0) / sigma) * 0.38 * displayAmplification
    ));
    const curve = new THREE.CatmullRomCurve3(points);
    const ray = new THREE.Mesh(
      new THREE.TubeGeometry(curve, Math.max(32, points.length * 2), 0.018, 6, false),
      new THREE.MeshBasicMaterial({ color: 0xffc878, transparent: true, opacity: 0.92, depthWrite: false })
    );
    ray.name = 'Computed weak-field null-ray path (display amplified)';
    scientificOverlayGroup.add(ray);
    const referencePoints = [
      new THREE.Vector3(points[0].x, MODEL.laserY, 0),
      new THREE.Vector3(points[points.length - 1].x, MODEL.laserY, 0),
    ];
    const reference = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(referencePoints),
      new THREE.LineDashedMaterial({ color: 0x6d8ba8, dashSize: 0.10, gapSize: 0.08, transparent: true, opacity: 0.5 })
    );
    reference.computeLineDistances();
    reference.name = 'Undeviated reference ray';
    scientificOverlayGroup.add(reference);
    const label = textSprite(`PYTHON RAY PATH / DISPLAY ×${displayAmplification.toExponential(1)}`, '#ffd59a');
    label.scale.set(3.8, 0.5, 1);
    label.position.set(MODEL.receiverX, 1.75, 0);
    scientificOverlayGroup.add(label);
    const note = document.getElementById('engineVisualNote');
    if (note) note.textContent = `Python-computed field samples are shown in normalized scene coordinates around the local optical test region, not as a transmitter-to-receiver travelling field. The weak-field ray curve is visually magnified ×${displayAmplification.toExponential(2)} so its shape can be seen; this is not to scale. The physical deflection remains the SI/radian value reported in the results panel.`;
  }

  scene.add(scientificOverlayGroup);
}

window.SpacetimeLabApplyScientificData = applyScientificEngineData;

function init() {
  if (!initScene()) return;
  bindControls();
  updateParamsFromInputs();
  resetPulse(false);
  window.dispatchEvent(new Event('spacetime:scene-ready'));
  window.addEventListener('beforeunload', () => {
    cancelAnimationFrame(animationFrameId);
    renderer?.dispose();
  });
  // Optional run configuration export shortcut from the keyboard.
  window.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'e') {
      event.preventDefault();
      exportRunConfiguration();
    }
  });
  const exportButton = document.createElement('button');
  exportButton.className = 'export-run-btn';
  exportButton.type = 'button';
  exportButton.textContent = 'EXPORT RUN CONFIG';
  exportButton.title = 'Download current normalized visualization parameters as JSON';
  exportButton.addEventListener('click', exportRunConfiguration);
  document.querySelector('.view-tools').appendChild(exportButton);
}

init();
