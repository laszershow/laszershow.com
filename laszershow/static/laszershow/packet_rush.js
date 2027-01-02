/**
 * Packet Rush — HTML5 Canvas neon lane-runner cabinet (laszer//cade).
 *
 * Game loop & scoring:
 * - `requestAnimationFrame` loop moving packets through lanes while players
 *   dodge corruption hazards and collect data bits to raise score and speed.
 * - Submits final scores to the shared `window.LaszerLeaderboard` bridge.
 *
 * localStorage keys:
 * - `laszercade_packet_rush_best`: Personal best score persisted locally.
 */
(function () {
  'use strict';

  var canvas = document.getElementById('packet-rush-canvas');
  if (!canvas) {
    return;
  }

  var ctx = canvas.getContext('2d');
  var scoreEl = document.getElementById('pr-score');
  var bestEl = document.getElementById('pr-best');
  var bitsEl = document.getElementById('pr-bits');
  var speedEl = document.getElementById('pr-speed');
  var overlayEl = document.getElementById('pr-overlay');
  var overlayTitleEl = document.getElementById('pr-overlay-title');
  var overlayMsgEl = document.getElementById('pr-overlay-msg');
  var startBtn = document.getElementById('pr-start-btn');
  var toggleBtn = document.getElementById('pr-toggle-btn');
  var leftBtn = document.getElementById('pr-left-btn');
  var rightBtn = document.getElementById('pr-right-btn');

  var STORAGE_KEY = 'laszercade_packet_rush_best';
  var LANES = 3;
  var QUIPS = [
    'dropped by the firewall!',
    '403 forbidden — route blocked.',
    'packet lost in transit.',
    'connection reset by peer!'
  ];

  var state = {
    running: false,
    paused: false,
    width: 760,
    height: 440,
    lane: 1,
    visualLane: 1,
    score: 0,
    distanceScore: 0,
    bits: 0,
    best: loadBest(),
    elapsed: 0,
    speedMult: 1,
    spawnTimer: 0.4,
    gridOffset: 0,
    lastFrame: 0,
    entities: [],
    particles: [],
    touchStartX: null
  };

  function loadBest() {
    try {
      return parseInt(window.localStorage.getItem(STORAGE_KEY) || '0', 10) || 0;
    } catch (e) {
      return 0;
    }
  }

  function saveBest(val) {
    try {
      window.localStorage.setItem(STORAGE_KEY, String(val));
    } catch (e) {}
  }

  function resizeCanvas() {
    var rect = canvas.getBoundingClientRect();
    if (!rect.width) return;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var logicalW = 760;
    var logicalH = rect.width < 520 ? 500 : 440;
    state.width = logicalW;
    state.height = logicalH;
    canvas.width = Math.round(logicalW * dpr);
    canvas.height = Math.round(logicalH * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function laneCenterX(laneIdx) {
    var trackMargin = state.width * 0.14;
    var trackW = state.width - trackMargin * 2;
    var laneW = trackW / LANES;
    return trackMargin + laneW * (laneIdx + 0.5);
  }

  function playerY() {
    return state.height - 68;
  }

  function updateHud() {
    scoreEl.textContent = String(state.score);
    bestEl.textContent = String(state.best);
    bitsEl.textContent = String(state.bits);
    speedEl.textContent = state.speedMult.toFixed(1) + 'x';
    toggleBtn.textContent = state.paused ? 'resume' : 'pause';
    toggleBtn.disabled = !state.running;
  }

  function spawnWave() {
    var allLanes = [0, 1, 2];
    var hazardCount = state.elapsed > 8 && Math.random() < 0.52 ? 2 : 1;
    // Shuffle lanes
    for (var i = allLanes.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var tmp = allLanes[i];
      allLanes[i] = allLanes[j];
      allLanes[j] = tmp;
    }

    var hazardLanes = allLanes.slice(0, hazardCount);
    var safeLane = allLanes[hazardCount];

    hazardLanes.forEach(function (laneIdx) {
      state.entities.push({
        kind: 'firewall',
        lane: laneIdx,
        y: -36,
        size: 32
      });
    });

    if (Math.random() < 0.65) {
      state.entities.push({
        kind: 'bit',
        lane: safeLane,
        y: -36,
        size: 18,
        spin: 0
      });
    }
  }

  function spawnBurst(x, y, color, count) {
    for (var i = 0; i < count; i++) {
      var angle = (Math.PI * 2 * i) / count + Math.random() * 0.4;
      var spd = 70 + Math.random() * 140;
      state.particles.push({
        x: x,
        y: y,
        vx: Math.cos(angle) * spd,
        vy: Math.sin(angle) * spd,
        life: 0.35 + Math.random() * 0.25,
        maxLife: 0.55,
        color: color
      });
    }
  }

  function moveLane(delta) {
    if (!state.running || state.paused) return;
    state.lane = Math.max(0, Math.min(LANES - 1, state.lane + delta));
  }

  function setLane(targetLane) {
    if (!state.running || state.paused) return;
    state.lane = Math.max(0, Math.min(LANES - 1, targetLane));
  }

  function startGame() {
    state.running = true;
    state.paused = false;
    state.lane = 1;
    state.visualLane = 1;
    state.score = 0;
    state.distanceScore = 0;
    state.bits = 0;
    state.elapsed = 0;
    state.speedMult = 1;
    state.spawnTimer = 0.45;
    state.entities = [];
    state.particles = [];
    overlayEl.classList.add('is-hidden');
    updateHud();
    if (typeof window.laszerTrack === 'function') {
      window.laszerTrack('game_start', 'packet_rush');
    }
    if (window.laszerLeaderboard && typeof window.laszerLeaderboard.startRun === 'function') {
      window.laszerLeaderboard.startRun('packet-rush', 'default');
    }
    state.lastFrame = performance.now();
    requestAnimationFrame(loop);
  }

  function endGame() {
    state.running = false;
    state.paused = false;
    if (state.score > state.best) {
      state.best = state.score;
      saveBest(state.best);
    }
    updateHud();
    if (typeof window.laszerTrack === 'function') {
      window.laszerTrack('game_over', 'packet_rush');
    }
    if (state.score > 0 && window.laszerLeaderboard && typeof window.laszerLeaderboard.submit === 'function') {
      window.laszerLeaderboard.submit('packet-rush', state.score, 'default');
    }
    var quip = QUIPS[Math.floor(Math.random() * QUIPS.length)];
    overlayTitleEl.textContent = 'packet dropped!';
    overlayMsgEl.textContent =
      'score: ' + state.score + ' (' + state.bits + ' bits · best: ' + state.best + ') — ' + quip;
    startBtn.textContent = 'reroute packet';
    overlayEl.classList.remove('is-hidden');
  }

  function togglePause() {
    if (!state.running) return;
    state.paused = !state.paused;
    updateHud();
    if (!state.paused) {
      state.lastFrame = performance.now();
      requestAnimationFrame(loop);
    }
  }

  function update(dt) {
    state.elapsed += dt;
    state.speedMult = Math.min(2.7, 1 + state.elapsed * 0.035);
    var scrollSpeed = 245 * state.speedMult;

    state.gridOffset = (state.gridOffset + scrollSpeed * dt) % 44;
    state.visualLane += (state.lane - state.visualLane) * Math.min(1, dt * 16);

    state.distanceScore += dt * 12 * state.speedMult;
    state.score = Math.floor(state.distanceScore) + state.bits * 25;
    if (state.score > state.best) {
      state.best = state.score;
      saveBest(state.best);
    }

    state.spawnTimer -= dt;
    if (state.spawnTimer <= 0) {
      spawnWave();
      state.spawnTimer = Math.max(0.42, 1.05 / Math.sqrt(state.speedMult));
    }

    var px = laneCenterX(state.visualLane);
    var py = playerY();

    for (var i = state.entities.length - 1; i >= 0; i--) {
      var ent = state.entities[i];
      ent.y += scrollSpeed * dt;
      if (ent.kind === 'bit') {
        ent.spin += dt * 4;
      }

      var ex = laneCenterX(ent.lane);
      var dx = Math.abs(ex - px);
      var dy = Math.abs(ent.y - py);

      if (ent.kind === 'firewall' && dx < 36 && dy < 34) {
        spawnBurst(px, py, '#ff00cc', 18);
        endGame();
        return;
      }

      if (ent.kind === 'bit' && dx < 42 && dy < 36) {
        state.bits += 1;
        state.score = Math.floor(state.distanceScore) + state.bits * 25;
        spawnBurst(ex, ent.y, '#ffff00', 10);
        state.entities.splice(i, 1);
        continue;
      }

      if (ent.y > state.height + 50) {
        state.entities.splice(i, 1);
      }
    }

    for (var p = state.particles.length - 1; p >= 0; p--) {
      var pt = state.particles[p];
      pt.x += pt.vx * dt;
      pt.y += pt.vy * dt;
      pt.life -= dt;
      if (pt.life <= 0) state.particles.splice(p, 1);
    }

    updateHud();
  }

  function drawTrack() {
    ctx.fillStyle = '#07070d';
    ctx.fillRect(0, 0, state.width, state.height);

    var trackMargin = state.width * 0.14;
    var trackW = state.width - trackMargin * 2;
    var laneW = trackW / LANES;

    // Horizontal scrolling speed lines
    ctx.strokeStyle = 'rgba(0, 229, 255, 0.08)';
    ctx.lineWidth = 1;
    for (var y = state.gridOffset; y < state.height; y += 44) {
      ctx.beginPath();
      ctx.moveTo(trackMargin, y);
      ctx.lineTo(state.width - trackMargin, y);
      ctx.stroke();
    }

    // Track outer rails
    ctx.strokeStyle = '#ff00cc';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(trackMargin, 0);
    ctx.lineTo(trackMargin, state.height);
    ctx.moveTo(state.width - trackMargin, 0);
    ctx.lineTo(state.width - trackMargin, state.height);
    ctx.stroke();

    // Inner dashed lane dividers
    ctx.save();
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.25)';
    ctx.lineWidth = 2;
    ctx.setLineDash([14, 14]);
    ctx.lineDashOffset = -state.gridOffset;
    for (var l = 1; l < LANES; l++) {
      var x = trackMargin + laneW * l;
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, state.height);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawEntities() {
    state.entities.forEach(function (ent) {
      var x = laneCenterX(ent.lane);
      var y = ent.y;

      if (ent.kind === 'firewall') {
        var r = ent.size;
        ctx.save();
        ctx.translate(x, y);
        ctx.fillStyle = 'rgba(255, 0, 85, 0.22)';
        ctx.strokeStyle = '#ff00cc';
        ctx.lineWidth = 3;
        ctx.fillRect(-r, -r * 0.72, r * 2, r * 1.44);
        ctx.strokeRect(-r, -r * 0.72, r * 2, r * 1.44);

        // Bold X pattern inside hazard block for instant non-color recognition
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.moveTo(-r * 0.55, -r * 0.42);
        ctx.lineTo(r * 0.55, r * 0.42);
        ctx.moveTo(r * 0.55, -r * 0.42);
        ctx.lineTo(-r * 0.55, r * 0.42);
        ctx.stroke();
        ctx.restore();
      } else {
        var d = ent.size;
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(Math.sin(ent.spin) * 0.25);
        ctx.fillStyle = 'rgba(255, 255, 0, 0.25)';
        ctx.strokeStyle = '#ffff00';
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.moveTo(0, -d);
        ctx.lineTo(d, 0);
        ctx.lineTo(0, d);
        ctx.lineTo(-d, 0);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }
    });
  }

  function drawPlayer() {
    var x = laneCenterX(state.visualLane);
    var y = playerY();

    ctx.save();
    ctx.translate(x, y);
    ctx.shadowColor = '#00e5ff';
    ctx.shadowBlur = 14;
    ctx.fillStyle = 'rgba(0, 229, 255, 0.25)';
    ctx.strokeStyle = '#00e5ff';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(0, -24);
    ctx.lineTo(22, 18);
    ctx.lineTo(0, 8);
    ctx.lineTo(-22, 18);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawParticles() {
    state.particles.forEach(function (pt) {
      var alpha = Math.max(0, pt.life / pt.maxLife);
      ctx.fillStyle = pt.color;
      ctx.globalAlpha = alpha;
      ctx.fillRect(pt.x - 2.5, pt.y - 2.5, 5, 5);
    });
    ctx.globalAlpha = 1;
  }

  function drawFrame() {
    drawTrack();
    drawEntities();
    drawPlayer();
    drawParticles();
  }

  function loop(now) {
    if (!state.running || state.paused) return;
    var dt = Math.min(0.05, (now - state.lastFrame) / 1000);
    state.lastFrame = now;
    update(dt);
    drawFrame();
    if (state.running) {
      requestAnimationFrame(loop);
    }
  }

  startBtn.addEventListener('click', startGame);
  toggleBtn.addEventListener('click', togglePause);
  if (leftBtn) leftBtn.addEventListener('click', function () { moveLane(-1); });
  if (rightBtn) rightBtn.addEventListener('click', function () { moveLane(1); });

  document.addEventListener('keydown', function (evt) {
    if (!state.running) return;
    if (evt.key === 'ArrowLeft' || evt.key === 'a' || evt.key === 'A') {
      evt.preventDefault();
      moveLane(-1);
    } else if (evt.key === 'ArrowRight' || evt.key === 'd' || evt.key === 'D') {
      evt.preventDefault();
      moveLane(1);
    } else if (evt.key === 'p' || evt.key === 'P') {
      togglePause();
    }
  });

  canvas.addEventListener('pointerdown', function (evt) {
    if (!state.running || state.paused) return;
    var rect = canvas.getBoundingClientRect();
    var relX = (evt.clientX - rect.left) / rect.width;
    state.touchStartX = evt.clientX;
    if (relX < 0.333) setLane(0);
    else if (relX < 0.666) setLane(1);
    else setLane(2);
  });

  canvas.addEventListener('pointerup', function (evt) {
    if (!state.running || state.paused || state.touchStartX === null) return;
    var deltaX = evt.clientX - state.touchStartX;
    state.touchStartX = null;
    if (Math.abs(deltaX) > 36) {
      moveLane(deltaX > 0 ? 1 : -1);
    }
  });

  window.addEventListener('resize', function () {
    resizeCanvas();
    drawFrame();
  });

  resizeCanvas();
  updateHud();
  drawFrame();
})();
