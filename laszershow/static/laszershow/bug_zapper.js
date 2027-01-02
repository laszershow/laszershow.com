/**
 * Bug Zapper — HTML5 Canvas reaction shooter cabinet (laszer//cade).
 *
 * Game loop & scoring:
 * - Fixed-timestep `requestAnimationFrame` loop spawning bugs across a neon
 *   grid; clicking/tapping bugs builds score and streak multipliers before
 *   the round timer expires.
 * - Submits final scores to the shared `window.LaszerLeaderboard` bridge.
 *
 * localStorage keys:
 * - `laszershow_bug_zapper_best`: Personal best score persisted locally.
 */
(function () {
  'use strict';

  var canvas = document.getElementById('bug-zapper-canvas');
  if (!canvas) {
    return;
  }

  var ctx = canvas.getContext('2d');
  var scoreEl = document.getElementById('bz-score');
  var bestEl = document.getElementById('bz-best');
  var streakEl = document.getElementById('bz-streak');
  var livesEl = document.getElementById('bz-lives');
  var overlayEl = document.getElementById('bz-overlay');
  var overlayTitleEl = document.getElementById('bz-overlay-title');
  var overlayMsgEl = document.getElementById('bz-overlay-msg');
  var startBtn = document.getElementById('bz-start-btn');
  var toggleBtn = document.getElementById('bz-toggle-btn');

  var STORAGE_KEY = 'laszershow_bug_zapper_best';
  var COLORS = {
    bg: '#07070d',
    grid: 'rgba(255, 255, 255, 0.06)',
    prodLine: '#ff00cc',
    pink: '#ff00cc',
    cyan: '#00e5ff',
    yellow: '#ffff00',
    lime: '#39ff14',
    red: '#ff3b3b',
    white: '#ffffff'
  };

  var ESCAPE_QUIPS = [
    'works on my machine...',
    'pushed straight to main!',
    'reopened as won\'t fix?',
    'hotfix incoming!'
  ];

  var GAME_OVER_QUIPS = [
    'prod is on fire. ship a hotfix?',
    'qa approved (mostly).',
    'that one was definitely a feature.',
    'zero bugs left... probably.'
  ];

  var state = {
    running: false,
    paused: false,
    width: 760,
    height: 440,
    score: 0,
    best: loadBest(),
    streak: 0,
    lives: 3,
    elapsed: 0,
    spawnTimer: 0,
    lastFrame: 0,
    shakeTime: 0,
    turretAngle: -Math.PI / 2,
    bugs: [],
    lasers: [],
    particles: [],
    popups: []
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
    } catch (e) {
      // Ignore storage errors in private browsing
    }
  }

  function resizeCanvas() {
    var rect = canvas.getBoundingClientRect();
    if (!rect.width) {
      return;
    }
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var logicalWidth = Math.max(280, Math.round(rect.width));
    var isMobile = logicalWidth < 520;
    var logicalHeight = isMobile
      ? Math.round(Math.min(420, Math.max(330, logicalWidth * 1.05)))
      : Math.round(Math.min(460, Math.max(360, logicalWidth * 0.56)));

    state.width = logicalWidth;
    state.height = logicalHeight;

    canvas.width = Math.round(logicalWidth * dpr);
    canvas.height = Math.round(logicalHeight * dpr);
    canvas.style.height = logicalHeight + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    if (!state.running) {
      drawFrame(0);
    }
  }

  function updateHud() {
    var mult = Math.min(4, 1 + Math.floor(state.streak / 4));
    scoreEl.textContent = String(state.score);
    bestEl.textContent = String(state.best);
    streakEl.textContent = 'x' + mult;
    livesEl.textContent = state.lives + ' / 3';
    livesEl.setAttribute('aria-label', state.lives + ' of 3 remaining');
    toggleBtn.textContent = state.paused ? 'resume' : 'pause';
    toggleBtn.disabled = !state.running;
  }

  function prodLineY() {
    return state.height - 46;
  }

  function turretPos() {
    return { x: state.width / 2, y: state.height - 16 };
  }

  function spawnBug() {
    var difficulty = Math.min(1, state.elapsed / 75);
    var roll = Math.random();
    var kind = 'standard';

    if (roll > 0.78 - difficulty * 0.12) {
      kind = 'blocker';
    } else if (roll > 0.48 - difficulty * 0.12) {
      kind = 'flaky';
    }

    var margin = 34;
    var x = margin + Math.random() * Math.max(40, state.width - margin * 2);
    var baseSpeed = 48 + difficulty * 68;

    if (kind === 'standard') {
      state.bugs.push({
        kind: 'standard',
        x: x,
        y: -20,
        radius: 17,
        hp: 1,
        maxHp: 1,
        points: 10,
        speed: baseSpeed * (0.9 + Math.random() * 0.35),
        phase: Math.random() * Math.PI * 2,
        drift: (Math.random() - 0.5) * 28,
        color: COLORS.pink,
        hitFlash: 0
      });
    } else if (kind === 'flaky') {
      state.bugs.push({
        kind: 'flaky',
        x: x,
        y: -22,
        radius: 18,
        hp: 1,
        maxHp: 1,
        points: 20,
        speed: baseSpeed * (1.05 + Math.random() * 0.35),
        phase: Math.random() * Math.PI * 2,
        drift: 90 + Math.random() * 55,
        color: COLORS.cyan,
        hitFlash: 0
      });
    } else {
      state.bugs.push({
        kind: 'blocker',
        x: x,
        y: -26,
        radius: 23,
        hp: 2,
        maxHp: 2,
        points: 35,
        speed: baseSpeed * (0.65 + Math.random() * 0.2),
        phase: Math.random() * Math.PI * 2,
        drift: (Math.random() - 0.5) * 18,
        color: COLORS.yellow,
        hitFlash: 0
      });
    }
  }

  function spawnParticles(x, y, color, count) {
    for (var i = 0; i < count; i++) {
      var angle = Math.random() * Math.PI * 2;
      var speed = 45 + Math.random() * 140;
      state.particles.push({
        x: x,
        y: y,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        life: 0.35 + Math.random() * 0.25,
        maxLife: 0.6,
        size: 2 + Math.random() * 3,
        color: color
      });
    }
  }

  function addPopup(x, y, text, color) {
    state.popups.push({
      x: Math.max(48, Math.min(state.width - 48, x)),
      y: Math.max(24, y),
      text: text,
      color: color,
      life: 0.9,
      maxLife: 0.9
    });
  }

  function fireAt(targetX, targetY) {
    if (!state.running || state.paused) {
      return;
    }

    var origin = turretPos();
    state.turretAngle = Math.atan2(targetY - origin.y, targetX - origin.x);

    // Generous hitbox for comfortable mobile tapping
    var tapBonus = state.width < 520 ? 18 : 11;
    var hitIndex = -1;
    var closestDist = Infinity;

    for (var i = 0; i < state.bugs.length; i++) {
      var b = state.bugs[i];
      var dx = targetX - b.x;
      var dy = targetY - b.y;
      var dist = Math.sqrt(dx * dx + dy * dy);
      if (dist <= b.radius + tapBonus && dist < closestDist) {
        closestDist = dist;
        hitIndex = i;
      }
    }

    var beamEndX = targetX;
    var beamEndY = targetY;
    var beamColor = COLORS.cyan;

    if (hitIndex !== -1) {
      var bug = state.bugs[hitIndex];
      beamEndX = bug.x;
      beamEndY = bug.y;
      beamColor = bug.color;
      bug.hp -= 1;
      bug.hitFlash = 0.14;

      if (bug.hp <= 0) {
        state.streak += 1;
        var mult = Math.min(4, 1 + Math.floor(state.streak / 4));
        var gained = bug.points * mult;
        state.score += gained;
        if (state.score > state.best) {
          state.best = state.score;
          saveBest(state.best);
        }
        spawnParticles(bug.x, bug.y, bug.color, 14);
        addPopup(
          bug.x,
          bug.y - 10,
          '+' + gained + (mult > 1 ? ' x' + mult : ''),
          bug.color
        );
        state.bugs.splice(hitIndex, 1);
      } else {
        spawnParticles(bug.x, bug.y, COLORS.white, 7);
        addPopup(bug.x, bug.y - 12, 'cracked!', COLORS.yellow);
      }
    } else {
      state.streak = 0;
      spawnParticles(targetX, targetY, 'rgba(255,255,255,0.6)', 4);
    }

    state.lasers.push({
      x1: origin.x,
      y1: origin.y - 8,
      x2: beamEndX,
      y2: beamEndY,
      color: beamColor,
      life: 0.16,
      maxLife: 0.16
    });

    updateHud();
  }

  function startGame() {
    state.running = true;
    state.paused = false;
    state.score = 0;
    state.streak = 0;
    state.lives = 3;
    state.elapsed = 0;
    state.spawnTimer = 0.25;
    state.shakeTime = 0;
    state.bugs = [];
    state.lasers = [];
    state.particles = [];
    state.popups = [];
    overlayEl.classList.add('is-hidden');
    updateHud();
    if (typeof window.laszerTrack === 'function') {
      window.laszerTrack('game_start', 'bug_zapper');
    }
    if (window.laszerLeaderboard && typeof window.laszerLeaderboard.startRun === 'function') {
      window.laszerLeaderboard.startRun('bug-zapper', 'default');
    }
    state.lastFrame = performance.now();
    requestAnimationFrame(loop);
  }

  function endGame() {
    state.running = false;
    state.paused = false;
    updateHud();
    if (typeof window.laszerTrack === 'function') {
      window.laszerTrack('game_over', 'bug_zapper');
    }
    if (state.score > 0 && window.laszerLeaderboard && typeof window.laszerLeaderboard.submit === 'function') {
      window.laszerLeaderboard.submit('bug-zapper', state.score, 'default');
    }

    var quip = GAME_OVER_QUIPS[Math.floor(Math.random() * GAME_OVER_QUIPS.length)];
    overlayTitleEl.textContent = 'deployment halted!';
    overlayMsgEl.textContent =
      'final score: ' + state.score + ' (best: ' + state.best + ') — ' + quip;
    startBtn.textContent = 'play again';
    overlayEl.classList.remove('is-hidden');
  }

  function togglePause() {
    if (!state.running) {
      return;
    }
    state.paused = !state.paused;
    updateHud();
    if (!state.paused) {
      state.lastFrame = performance.now();
      requestAnimationFrame(loop);
    } else {
      drawFrame(0);
    }
  }

  function update(dt) {
    state.elapsed += dt;
    state.spawnTimer -= dt;
    if (state.shakeTime > 0) {
      state.shakeTime = Math.max(0, state.shakeTime - dt);
    }

    var spawnInterval = Math.max(0.42, 1.25 - state.elapsed * 0.011);
    if (state.spawnTimer <= 0) {
      spawnBug();
      state.spawnTimer = spawnInterval;
    }

    var dangerY = prodLineY();
    for (var i = state.bugs.length - 1; i >= 0; i--) {
      var b = state.bugs[i];
      b.phase += dt * 4.5;
      b.y += b.speed * dt;
      if (b.hitFlash > 0) {
        b.hitFlash = Math.max(0, b.hitFlash - dt);
      }

      if (b.kind === 'flaky') {
        b.x += Math.sin(b.phase) * b.drift * dt;
      } else {
        b.x += b.drift * dt;
      }

      if (b.x < b.radius + 8) {
        b.x = b.radius + 8;
        b.drift = Math.abs(b.drift);
      } else if (b.x > state.width - b.radius - 8) {
        b.x = state.width - b.radius - 8;
        b.drift = -Math.abs(b.drift);
      }

      if (b.y + b.radius >= dangerY) {
        state.bugs.splice(i, 1);
        state.lives -= 1;
        state.streak = 0;
        state.shakeTime = 0.22;
        spawnParticles(b.x, dangerY, COLORS.red, 16);
        var quip = ESCAPE_QUIPS[Math.floor(Math.random() * ESCAPE_QUIPS.length)];
        addPopup(b.x, dangerY - 14, quip, COLORS.red);
        updateHud();
        if (state.lives <= 0) {
          endGame();
          return;
        }
      }
    }

    for (var l = state.lasers.length - 1; l >= 0; l--) {
      state.lasers[l].life -= dt;
      if (state.lasers[l].life <= 0) {
        state.lasers.splice(l, 1);
      }
    }

    for (var p = state.particles.length - 1; p >= 0; p--) {
      var part = state.particles[p];
      part.x += part.vx * dt;
      part.y += part.vy * dt;
      part.life -= dt;
      if (part.life <= 0) {
        state.particles.splice(p, 1);
      }
    }

    for (var f = state.popups.length - 1; f >= 0; f--) {
      var pop = state.popups[f];
      pop.y -= 28 * dt;
      pop.life -= dt;
      if (pop.life <= 0) {
        state.popups.splice(f, 1);
      }
    }
  }

  function drawGrid() {
    ctx.fillStyle = COLORS.bg;
    ctx.fillRect(0, 0, state.width, state.height);

    ctx.strokeStyle = COLORS.grid;
    ctx.lineWidth = 1;
    var step = 36;
    ctx.beginPath();
    for (var x = step; x < state.width; x += step) {
      ctx.moveTo(x, 0);
      ctx.lineTo(x, state.height);
    }
    for (var y = step; y < state.height; y += step) {
      ctx.moveTo(0, y);
      ctx.lineTo(state.width, y);
    }
    ctx.stroke();

    // PROD boundary line
    var lineY = prodLineY();
    ctx.save();
    ctx.strokeStyle = COLORS.prodLine;
    ctx.setLineDash([8, 6]);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, lineY);
    ctx.lineTo(state.width, lineY);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = 'rgba(255, 0, 204, 0.75)';
    ctx.font = 'bold 11px Roboto, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText('PROD LINE', 10, lineY - 6);
    ctx.restore();
  }

  function drawBug(b) {
    ctx.save();
    ctx.translate(b.x, b.y);
    var stroke = b.hitFlash > 0 ? COLORS.white : b.color;
    ctx.strokeStyle = stroke;
    ctx.fillStyle = 'rgba(10, 10, 18, 0.9)';
    ctx.lineWidth = 2.5;
    ctx.shadowColor = b.color;
    ctx.shadowBlur = 10;

    if (b.kind === 'standard') {
      // Circle beetle with antennae
      ctx.beginPath();
      ctx.arc(0, 0, b.radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(-6, -b.radius);
      ctx.lineTo(-10, -b.radius - 7);
      ctx.moveTo(6, -b.radius);
      ctx.lineTo(10, -b.radius - 7);
      ctx.moveTo(-b.radius, -4);
      ctx.lineTo(-b.radius - 6, -6);
      ctx.moveTo(-b.radius, 4);
      ctx.lineTo(-b.radius - 6, 6);
      ctx.moveTo(b.radius, -4);
      ctx.lineTo(b.radius + 6, -6);
      ctx.moveTo(b.radius, 4);
      ctx.lineTo(b.radius + 6, 6);
      ctx.stroke();
    } else if (b.kind === 'flaky') {
      // Diamond glitch bug
      ctx.beginPath();
      ctx.moveTo(0, -b.radius);
      ctx.lineTo(b.radius, 0);
      ctx.lineTo(0, b.radius);
      ctx.lineTo(-b.radius, 0);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = stroke;
      ctx.font = 'bold 12px Roboto, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('?', 0, 1);
    } else {
      // Hexagon P0 blocker bug
      ctx.beginPath();
      for (var s = 0; s < 6; s++) {
        var ang = (Math.PI / 3) * s - Math.PI / 6;
        var px = Math.cos(ang) * b.radius;
        var py = Math.sin(ang) * b.radius;
        if (s === 0) {
          ctx.moveTo(px, py);
        } else {
          ctx.lineTo(px, py);
        }
      }
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = stroke;
      ctx.font = 'bold 12px Roboto, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(b.hp === 2 ? 'P0' : '!', 0, 1);
    }

    ctx.restore();
  }

  function drawTurret() {
    var origin = turretPos();
    ctx.save();
    ctx.translate(origin.x, origin.y);

    // Barrel
    ctx.save();
    ctx.rotate(state.turretAngle);
    ctx.strokeStyle = COLORS.cyan;
    ctx.lineWidth = 4;
    ctx.shadowColor = COLORS.cyan;
    ctx.shadowBlur = 10;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(22, 0);
    ctx.stroke();
    ctx.restore();

    // Base dome
    ctx.fillStyle = '#11111d';
    ctx.strokeStyle = COLORS.pink;
    ctx.lineWidth = 2.5;
    ctx.shadowColor = COLORS.pink;
    ctx.shadowBlur = 10;
    ctx.beginPath();
    ctx.arc(0, 0, 13, Math.PI, 0);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawFrame() {
    ctx.save();
    if (state.shakeTime > 0) {
      var mag = 5 * (state.shakeTime / 0.22);
      ctx.translate((Math.random() - 0.5) * mag * 2, (Math.random() - 0.5) * mag * 2);
    }

    drawGrid();

    for (var l = 0; l < state.lasers.length; l++) {
      var laser = state.lasers[l];
      var alpha = Math.max(0, laser.life / laser.maxLife);
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = laser.color;
      ctx.lineWidth = 5;
      ctx.shadowColor = laser.color;
      ctx.shadowBlur = 14;
      ctx.beginPath();
      ctx.moveTo(laser.x1, laser.y1);
      ctx.lineTo(laser.x2, laser.y2);
      ctx.stroke();

      ctx.strokeStyle = COLORS.white;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(laser.x1, laser.y1);
      ctx.lineTo(laser.x2, laser.y2);
      ctx.stroke();
      ctx.restore();
    }

    for (var i = 0; i < state.bugs.length; i++) {
      drawBug(state.bugs[i]);
    }

    for (var p = 0; p < state.particles.length; p++) {
      var part = state.particles[p];
      ctx.save();
      ctx.globalAlpha = Math.max(0, part.life / part.maxLife);
      ctx.fillStyle = part.color;
      ctx.fillRect(part.x - part.size / 2, part.y - part.size / 2, part.size, part.size);
      ctx.restore();
    }

    drawTurret();

    for (var f = 0; f < state.popups.length; f++) {
      var pop = state.popups[f];
      ctx.save();
      ctx.globalAlpha = Math.max(0, pop.life / pop.maxLife);
      ctx.fillStyle = pop.color;
      ctx.font = 'bold 14px Roboto, sans-serif';
      ctx.textAlign = 'center';
      ctx.shadowColor = '#000000';
      ctx.shadowBlur = 4;
      ctx.fillText(pop.text, pop.x, pop.y);
      ctx.restore();
    }

    if (state.paused) {
      ctx.fillStyle = 'rgba(0, 0, 0, 0.55)';
      ctx.fillRect(0, 0, state.width, state.height);
      ctx.fillStyle = COLORS.cyan;
      ctx.font = 'bold 28px Roboto, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('PAUSED', state.width / 2, state.height / 2);
    }

    ctx.restore();
  }

  function loop(now) {
    if (!state.running || state.paused) {
      return;
    }
    var dt = Math.min(0.05, Math.max(0, (now - state.lastFrame) / 1000));
    state.lastFrame = now;
    update(dt);
    drawFrame();
    if (state.running && !state.paused) {
      requestAnimationFrame(loop);
    }
  }

  function getCanvasCoords(evt) {
    var rect = canvas.getBoundingClientRect();
    return {
      x: evt.clientX - rect.left,
      y: evt.clientY - rect.top
    };
  }

  canvas.addEventListener('pointerdown', function (evt) {
    evt.preventDefault();
    var pt = getCanvasCoords(evt);
    fireAt(pt.x, pt.y);
  });

  canvas.addEventListener('pointermove', function (evt) {
    if (!state.running || state.paused) {
      return;
    }
    var pt = getCanvasCoords(evt);
    var origin = turretPos();
    state.turretAngle = Math.atan2(pt.y - origin.y, pt.x - origin.x);
  });

  startBtn.addEventListener('click', startGame);
  toggleBtn.addEventListener('click', togglePause);

  document.addEventListener('visibilitychange', function () {
    if (document.hidden && state.running && !state.paused) {
      togglePause();
    }
  });

  window.addEventListener('resize', resizeCanvas);
  if (typeof window.ResizeObserver === 'function' && canvas.parentElement) {
    new window.ResizeObserver(resizeCanvas).observe(canvas.parentElement);
  }
  updateHud();
  resizeCanvas();
})();
