// ── State ──────────────────────────────────────────────────────────────────
const state = {
  clubs: [],
  selectedClubId: null,
  sideChart: null,
  topChart: null,
};

// ── DOM refs ───────────────────────────────────────────────────────────────
const $ = id => document.getElementById(id);

const sliders = {
  clubSpeed:  { el: $('club-speed'),  val: $('val-club-speed'),  fmt: v => v },
  clubPath:   { el: $('club-path'),   val: $('val-club-path'),   fmt: v => parseFloat(v).toFixed(1) },
  faceAngle:  { el: $('face-angle'),  val: $('val-face-angle'),  fmt: v => parseFloat(v).toFixed(1) },
  windSpeed:  { el: $('wind-speed'),  val: $('val-wind-speed'),  fmt: v => v },
  windDir:    { el: $('wind-dir'),    val: $('val-wind-dir'),    fmt: v => v },
  altitude:   { el: $('altitude'),    val: $('val-altitude'),    fmt: v => v },
};

// ── Init ───────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initSliders();
  loadClubs();
  $('simulate-btn').addEventListener('click', runSimulation);
});

function initSliders() {
  Object.values(sliders).forEach(({ el, val, fmt }) => {
    val.textContent = fmt(el.value);
    el.addEventListener('input', () => { val.textContent = fmt(el.value); });
  });
}

// ── Club Loading ───────────────────────────────────────────────────────────
async function loadClubs() {
  const res = await fetch('/api/clubs');
  const data = await res.json();
  state.clubs = data.clubs;
  renderClubGrid(data.clubs);
  selectClub(data.clubs[0].id);
}

function renderClubGrid(clubs) {
  const grid = $('club-grid');
  grid.innerHTML = '';
  clubs.forEach(club => {
    const btn = document.createElement('button');
    btn.className = 'club-btn';
    btn.dataset.id = club.id;
    btn.textContent = club.name;
    btn.addEventListener('click', () => selectClub(club.id));
    grid.appendChild(btn);
  });
}

function selectClub(id) {
  state.selectedClubId = id;
  document.querySelectorAll('.club-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.id === id);
  });

  const club = state.clubs.find(c => c.id === id);
  if (!club) return;

  // Pre-fill club speed with baseline
  sliders.clubSpeed.el.value = club.baseline_club_speed;
  sliders.clubSpeed.val.textContent = club.baseline_club_speed;
}

// ── Simulation ─────────────────────────────────────────────────────────────
async function runSimulation() {
  const btn = $('simulate-btn');
  const errEl = $('error-msg');

  btn.classList.add('loading');
  btn.textContent = 'Simulating…';
  errEl.classList.add('hidden');

  const payload = {
    club_id:       state.selectedClubId,
    club_path:     parseFloat(sliders.clubPath.el.value),
    face_angle:    parseFloat(sliders.faceAngle.el.value),
    club_speed:    parseFloat(sliders.clubSpeed.el.value),
    wind_speed:    parseFloat(sliders.windSpeed.el.value),
    wind_direction: parseFloat(sliders.windDir.el.value),
    altitude:      parseFloat(sliders.altitude.el.value),
  };

  try {
    const res = await fetch('/api/full-shot', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (!res.ok) {
      showError(data.error || 'Simulation failed.');
      return;
    }

    renderResults(data, payload.club_path, payload.face_angle);
  } catch (e) {
    showError('Network error — is the server running?');
  } finally {
    btn.classList.remove('loading');
    btn.textContent = 'Simulate Shot';
  }
}

function showError(msg) {
  const el = $('error-msg');
  el.textContent = msg;
  el.classList.remove('hidden');
}

// ── Results Rendering ──────────────────────────────────────────────────────
function renderResults(data, clubPath, faceAngle) {
  const { swing_analysis: swing, trajectory: traj } = data;

  $('placeholder').classList.add('hidden');

  updateShotInfo(swing, traj);
  updateSideChart(traj.trajectory);
  updateTopChart(traj.trajectory);
  drawSwingDiagram(clubPath, faceAngle, swing.shot_shape);

  $('shot-info').classList.remove('hidden');
}

function updateShotInfo(swing, traj) {
  const shape = swing.shot_shape;
  const badge = $('shot-shape-badge');
  badge.textContent = shape;
  badge.className = 'shot-badge badge-' + shape.toLowerCase();

  $('stat-carry').textContent    = traj.carry;
  $('stat-height').textContent   = traj.max_height;

  const lat = traj.lateral_offset;
  $('stat-lateral').textContent  = (lat >= 0 ? '+' : '') + lat + (lat > 0 ? ' L' : lat < 0 ? ' R' : '');
  $('stat-time').textContent     = traj.flight_time;
  $('stat-ball-speed').textContent = swing.ball_speed;
  $('stat-spin').textContent     = Math.round(swing.spin_rate).toLocaleString();
  $('shot-description').textContent = swing.description;
}

// ── Chart.js ───────────────────────────────────────────────────────────────
const CHART_OPTS_BASE = {
  responsive: true,
  maintainAspectRatio: true,
  animation: { duration: 400 },
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        label: ctx => ` ${ctx.parsed.x.toFixed(1)} yd, ${ctx.parsed.y.toFixed(1)} yd`,
      },
    },
  },
};

function buildDataset(points, xKey, yKey, color) {
  return {
    data: points.map(p => ({ x: p[xKey], y: p[yKey] })),
    showLine: true,
    borderColor: color,
    backgroundColor: color + '18',
    pointRadius: 0,
    borderWidth: 2.5,
    tension: 0.35,
    fill: true,
  };
}

function updateSideChart(points) {
  const ds = buildDataset(points, 'x', 'y', '#4ade80');

  if (state.sideChart) {
    state.sideChart.data.datasets[0] = ds;
    state.sideChart.update();
    return;
  }

  state.sideChart = new Chart($('chart-side'), {
    type: 'scatter',
    data: { datasets: [ds] },
    options: {
      ...CHART_OPTS_BASE,
      scales: {
        x: {
          title: { display: true, text: 'Distance (yards)', color: '#94a3b8' },
          min: 0,
          ticks: { color: '#94a3b8' },
          grid: { color: '#334155' },
        },
        y: {
          title: { display: true, text: 'Height (yards)', color: '#94a3b8' },
          min: 0,
          ticks: { color: '#94a3b8' },
          grid: { color: '#334155' },
        },
      },
    },
  });
}

function updateTopChart(points) {
  const ds = buildDataset(points, 'x', 'z', '#60a5fa');

  // Add target line annotation dataset
  const maxX = points[points.length - 1]?.x ?? 200;
  const targetLine = {
    data: [{ x: 0, y: 0 }, { x: maxX, y: 0 }],
    showLine: true,
    borderColor: '#334155',
    borderDash: [6, 4],
    pointRadius: 0,
    borderWidth: 1.5,
    fill: false,
  };

  if (state.topChart) {
    state.topChart.data.datasets[0] = ds;
    state.topChart.data.datasets[1] = targetLine;
    state.topChart.update();
    return;
  }

  state.topChart = new Chart($('chart-top'), {
    type: 'scatter',
    data: { datasets: [ds, targetLine] },
    options: {
      ...CHART_OPTS_BASE,
      aspectRatio: 2.5,
      scales: {
        x: {
          title: { display: true, text: 'Distance (yards)', color: '#94a3b8' },
          min: 0,
          ticks: { color: '#94a3b8' },
          grid: { color: '#334155' },
        },
        y: {
          title: { display: true, text: 'Lateral (yards)', color: '#94a3b8' },
          ticks: { color: '#94a3b8' },
          grid: { color: '#334155' },
        },
      },
    },
  });
}

// ── Swing Path Canvas ──────────────────────────────────────────────────────
function drawSwingDiagram(clubPathDeg, faceAngleDeg, shotShape) {
  const canvas = $('swing-canvas');
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  const cx = W / 2, cy = H / 2 + 20;

  ctx.clearRect(0, 0, W, H);

  // Background
  ctx.fillStyle = '#0f172a';
  ctx.fillRect(0, 0, W, H);

  const arrowLen = 90;

  // Helper: draw arrow from center at given angle (0 = up/target, + = right)
  function drawArrow(angleDeg, color, label, lineWidth = 2.5) {
    const rad = ((angleDeg - 90) * Math.PI) / 180; // offset so 0deg = up
    const ex = cx + arrowLen * Math.cos(rad);
    const ey = cy + arrowLen * Math.sin(rad);
    const sx = cx - (arrowLen * 0.5) * Math.cos(rad);
    const sy = cy - (arrowLen * 0.5) * Math.sin(rad);

    ctx.beginPath();
    ctx.moveTo(sx, sy);
    ctx.lineTo(ex, ey);
    ctx.strokeStyle = color;
    ctx.lineWidth = lineWidth;
    ctx.setLineDash([]);
    ctx.stroke();

    // Arrowhead
    const headLen = 10;
    const headAngle = 0.4;
    ctx.beginPath();
    ctx.moveTo(ex, ey);
    ctx.lineTo(
      ex - headLen * Math.cos(rad - headAngle),
      ey - headLen * Math.sin(rad - headAngle)
    );
    ctx.moveTo(ex, ey);
    ctx.lineTo(
      ex - headLen * Math.cos(rad + headAngle),
      ey - headLen * Math.sin(rad + headAngle)
    );
    ctx.stroke();

    // Label
    const lx = cx + (arrowLen + 18) * Math.cos(rad);
    const ly = cy + (arrowLen + 18) * Math.sin(rad);
    ctx.fillStyle = color;
    ctx.font = 'bold 11px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, lx, ly);
  }

  // Target line (dashed horizontal, pointing up/toward target)
  ctx.beginPath();
  ctx.moveTo(cx, cy - arrowLen - 5);
  ctx.lineTo(cx, cy + arrowLen * 0.5);
  ctx.strokeStyle = '#475569';
  ctx.lineWidth = 1.5;
  ctx.setLineDash([6, 4]);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#475569';
  ctx.font = '10px sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('TARGET', cx, cy - arrowLen - 14);

  // Impact point
  ctx.beginPath();
  ctx.arc(cx, cy, 6, 0, 2 * Math.PI);
  ctx.fillStyle = '#4ade80';
  ctx.fill();

  // Club path arrow (blue, angled by club path degrees)
  drawArrow(clubPathDeg, '#60a5fa', `PATH ${clubPathDeg > 0 ? '+' : ''}${clubPathDeg.toFixed(1)}°`);

  // Face angle arrow (red)
  drawArrow(faceAngleDeg, '#f87171', `FACE ${faceAngleDeg > 0 ? '+' : ''}${faceAngleDeg.toFixed(1)}°`, 2);

  // Shot shape label
  const shapeColors = {
    STRAIGHT: '#4ade80', DRAW: '#60a5fa', HOOK: '#8b5cf6',
    FADE: '#fbbf24', SLICE: '#f87171', PUSH: '#fb923c', PULL: '#f472b6',
  };
  const col = shapeColors[shotShape] || '#e2e8f0';
  ctx.fillStyle = col;
  ctx.font = 'bold 13px sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText(shotShape, cx, 18);
}
