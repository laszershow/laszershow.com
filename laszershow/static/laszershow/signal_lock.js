/**
 * Signal Lock — audiovisual pattern-memory cabinet (laszer//cade).
 *
 * Game loop & scoring:
 * - Plays an expanding sequence of neon pad flashes + Web Audio tones;
 *   each completed round increases score across Daily and Endless modes.
 * - Submits final scores to the shared `window.LaszerLeaderboard` bridge.
 *
 * localStorage keys:
 * - `laszercade_signal_lock_daily_<YYYY-MM-DD>`: Best score for today's daily.
 * - `laszercade_signal_lock_best`: All-time personal best in Endless mode.
 */
(function () {
  'use strict';

  var app = document.getElementById('signal-lock-app');
  if (!app) {
    return;
  }

  var pads = Array.prototype.slice.call(app.querySelectorAll('.sl-pad'));
  var modeTabs = app.querySelectorAll('.sl-mode-tab');
  var soundBtn = document.getElementById('sl-sound-btn');
  var startBtn = document.getElementById('sl-start-btn');
  var roundEl = document.getElementById('sl-round');
  var bestEl = document.getElementById('sl-best');
  var statusEl = document.getElementById('sl-status');
  var msgEl = document.getElementById('sl-message');

  var PAD_FREQS = [261.63, 329.63, 392.0, 523.25];
  var audioCtx = null;

  function todayIso() {
    var parts = new Intl.DateTimeFormat('en-US', {
      timeZone: 'America/Los_Angeles',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    }).formatToParts(new Date());
    var map = {};
    for (var i = 0; i < parts.length; i++) {
      map[parts[i].type] = parts[i].value;
    }
    return map.year + '-' + map.month + '-' + map.day;
  }

  function makeSeededRng(seedStr) {
    var h = 2166136261;
    for (var i = 0; i < seedStr.length; i++) {
      h ^= seedStr.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return function () {
      h += 0x6d2b79f5;
      var t = Math.imul(h ^ (h >>> 15), 1 | h);
      t ^= t + Math.imul(t ^ (t >>> 7), 61 | t);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  var state = {
    mode: 'endless',
    soundOn: true,
    active: false,
    acceptingInput: false,
    sequence: [],
    inputIndex: 0,
    round: 0,
    best: 0,
    rng: Math.random,
    timers: []
  };

  function bestKey(mode) {
    return mode === 'daily'
      ? 'laszercade_signal_lock_daily_' + todayIso()
      : 'laszercade_signal_lock_best';
  }

  function loadBest(mode) {
    try {
      return parseInt(window.localStorage.getItem(bestKey(mode)) || '0', 10) || 0;
    } catch (e) {
      return 0;
    }
  }

  function saveBest(mode, val) {
    try {
      window.localStorage.setItem(bestKey(mode), String(val));
    } catch (e) {}
  }

  function clearTimers() {
    state.timers.forEach(function (id) {
      clearTimeout(id);
    });
    state.timers = [];
  }

  function schedule(fn, delay) {
    var id = setTimeout(fn, delay);
    state.timers.push(id);
    return id;
  }

  function playTone(freq, durationMs, wave) {
    if (!state.soundOn) return;
    try {
      var AudioCtor = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtor) return;
      if (!audioCtx) audioCtx = new AudioCtor();
      if (audioCtx.state === 'suspended') audioCtx.resume();

      var osc = audioCtx.createOscillator();
      var gain = audioCtx.createGain();
      osc.type = wave || 'triangle';
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.001, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.16, audioCtx.currentTime + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + durationMs / 1000);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + durationMs / 1000 + 0.02);
    } catch (e) {}
  }

  function flashPad(padIdx, durationMs) {
    var pad = pads[padIdx];
    if (!pad) return;
    pad.classList.add('is-lit');
    playTone(PAD_FREQS[padIdx], durationMs, 'triangle');
    schedule(function () {
      pad.classList.remove('is-lit');
    }, durationMs);
  }

  function updateHud(statusText, messageText) {
    roundEl.textContent = String(state.round);
    bestEl.textContent = String(state.best);
    if (statusText) statusEl.textContent = statusText;
    if (messageText !== undefined) msgEl.textContent = messageText;
    pads.forEach(function (p) {
      p.disabled = !state.acceptingInput;
    });
  }

  function playNextRound() {
    state.round += 1;
    state.inputIndex = 0;
    state.acceptingInput = false;
    state.sequence.push(Math.floor(state.rng() * 4));

    var stepMs = Math.max(240, 560 - Math.floor((state.round - 1) / 3) * 45);
    var litMs = Math.max(150, Math.floor(stepMs * 0.62));

    updateHud('watching', 'round ' + state.round + ' — watch the signal...');

    state.sequence.forEach(function (padIdx, stepIdx) {
      schedule(function () {
        flashPad(padIdx, litMs);
      }, 420 + stepIdx * stepMs);
    });

    schedule(function () {
      state.acceptingInput = true;
      updateHud('repeat', 'your turn — repeat ' + state.sequence.length + ' signal' + (state.sequence.length === 1 ? '' : 's') + '.');
    }, 450 + state.sequence.length * stepMs);
  }

  function handlePadInput(padIdx) {
    if (!state.active || !state.acceptingInput) {
      return;
    }

    flashPad(padIdx, 190);
    var expected = state.sequence[state.inputIndex];

    if (padIdx !== expected) {
      state.active = false;
      state.acceptingInput = false;
      clearTimers();
      playTone(130, 360, 'sawtooth');
      var completedRounds = Math.max(0, state.round - 1);
      if (completedRounds > state.best) {
        state.best = completedRounds;
        saveBest(state.mode, state.best);
      }
      pads[padIdx].classList.add('is-error');
      schedule(function () {
        pads[padIdx].classList.remove('is-error');
      }, 420);
      startBtn.textContent = 'retry signal';
      updateHud(
        'signal lost',
        'mismatch on round ' + state.round + ' (cleared ' + completedRounds + '). hit retry to go again!'
      );
      if (typeof window.laszerTrack === 'function') {
        window.laszerTrack('game_over', 'signal_lock');
      }
      if (completedRounds > 0 && window.laszerLeaderboard && typeof window.laszerLeaderboard.submit === 'function') {
        window.laszerLeaderboard.submit('signal-lock', completedRounds, state.mode);
      }
      return;
    }

    state.inputIndex += 1;
    if (state.inputIndex === state.sequence.length) {
      state.acceptingInput = false;
      if (state.round > state.best) {
        state.best = state.round;
        saveBest(state.mode, state.best);
      }
      updateHud('locked!', 'signal locked! advancing to round ' + (state.round + 1) + '...');
      schedule(playNextRound, 680);
    } else {
      updateHud('repeat', 'locked ' + state.inputIndex + ' / ' + state.sequence.length + '...');
    }
  }

  function startGame() {
    clearTimers();
    state.active = true;
    state.acceptingInput = false;
    state.sequence = [];
    state.inputIndex = 0;
    state.round = 0;
    state.best = loadBest(state.mode);
    state.rng =
      state.mode === 'daily'
        ? makeSeededRng('laszercade:signal-lock:' + todayIso())
        : Math.random;

    startBtn.textContent = 'restart';
    if (typeof window.laszerTrack === 'function') {
      window.laszerTrack('game_start', 'signal_lock');
    }
    if (window.laszerLeaderboard && typeof window.laszerLeaderboard.startRun === 'function') {
      window.laszerLeaderboard.startRun('signal-lock', state.mode);
    }
    playNextRound();
  }

  function setMode(mode) {
    clearTimers();
    state.mode = mode;
    state.active = false;
    state.acceptingInput = false;
    state.round = 0;
    state.best = loadBest(mode);
    modeTabs.forEach(function (t) {
      var active = t.getAttribute('data-mode') === mode;
      t.classList.toggle('is-active', active);
      t.setAttribute('aria-selected', active ? 'true' : 'false');
    });
    startBtn.textContent = 'start signal';
    updateHud(
      'standby',
      mode === 'daily'
        ? 'daily signal (' + todayIso() + ') — same sequence for everyone today!'
        : 'endless mode — press start and repeat each escalating signal.'
    );
    if (window.laszerLeaderboard && typeof window.laszerLeaderboard.load === 'function') {
      window.laszerLeaderboard.load('signal-lock', mode, mode === 'daily' ? todayIso() : '');
    }
  }

  pads.forEach(function (pad) {
    pad.addEventListener('click', function () {
      var idx = parseInt(pad.getAttribute('data-pad'), 10);
      handlePadInput(idx);
    });
  });

  modeTabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      var m = tab.getAttribute('data-mode');
      if (m && m !== state.mode) {
        setMode(m);
      }
    });
  });

  soundBtn.addEventListener('click', function () {
    state.soundOn = !state.soundOn;
    soundBtn.textContent = state.soundOn ? 'sound: on' : 'sound: off';
    soundBtn.setAttribute('aria-pressed', state.soundOn ? 'true' : 'false');
  });

  startBtn.addEventListener('click', startGame);

  document.addEventListener('keydown', function (evt) {
    if (!state.active || !state.acceptingInput) return;
    if (evt.key >= '1' && evt.key <= '4') {
      evt.preventDefault();
      handlePadInput(parseInt(evt.key, 10) - 1);
    }
  });

  setMode('endless');
})();
