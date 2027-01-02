/**
 * Shared zero-asset Web Audio synthesizer and mute toggle (laszer//cade).
 *
 * Exposes `window.LaszerAudio` for lightweight retro sound effects across
 * cabinets while respecting user mute preferences and autoplay policies.
 *
 * localStorage keys:
 * - `laszercade_muted`: `'1'` when muted, `'0'` when unmuted.
 */
(function () {
  'use strict';

  var MUTE_KEY = 'laszercade_muted';
  var audioCtx = null;

  function isMuted() {
    try {
      return window.localStorage.getItem(MUTE_KEY) === '1';
    } catch (e) {
      return false;
    }
  }

  function setMuted(muted) {
    try {
      window.localStorage.setItem(MUTE_KEY, muted ? '1' : '0');
    } catch (e) {}
    syncMuteButtons();
  }

  function toggleMute() {
    var next = !isMuted();
    setMuted(next);
    if (!next) {
      uiTick();
    }
    return next;
  }

  function getContext() {
    if (isMuted()) {
      return null;
    }
    var Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) {
      return null;
    }
    if (!audioCtx) {
      try {
        audioCtx = new Ctx();
      } catch (e) {
        return null;
      }
    }
    if (audioCtx.state === 'suspended') {
      try {
        audioCtx.resume();
      } catch (e) {}
    }
    return audioCtx;
  }

  function playTone(freq, endFreq, duration, type, gainPeak, delay) {
    var ctx = getContext();
    if (!ctx) return;
    try {
      var now = ctx.currentTime + (delay || 0);
      var osc = ctx.createOscillator();
      var gain = ctx.createGain();
      osc.type = type || 'square';
      osc.frequency.setValueAtTime(freq, now);
      if (endFreq && endFreq !== freq) {
        osc.frequency.exponentialRampToValueAtTime(Math.max(20, endFreq), now + duration);
      }
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.linearRampToValueAtTime(gainPeak || 0.08, now + 0.01);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + duration + 0.02);
    } catch (e) {
      // Never throw on restricted audio devices
    }
  }

  function zap() {
    playTone(880, 220, 0.09, 'sawtooth', 0.07, 0);
  }

  function hit() {
    playTone(180, 70, 0.14, 'square', 0.09, 0);
  }

  function shieldHit() {
    playTone(320, 140, 0.16, 'triangle', 0.09, 0);
  }

  function pickup() {
    playTone(520, 780, 0.08, 'sine', 0.08, 0);
    playTone(780, 1040, 0.09, 'sine', 0.07, 0.06);
  }

  function combo() {
    playTone(440, 660, 0.08, 'triangle', 0.08, 0);
    playTone(660, 880, 0.1, 'triangle', 0.08, 0.07);
  }

  function roundClear() {
    playTone(523.25, 523.25, 0.09, 'triangle', 0.08, 0);
    playTone(659.25, 659.25, 0.09, 'triangle', 0.08, 0.09);
    playTone(783.99, 1046.5, 0.18, 'triangle', 0.09, 0.18);
  }

  function submitWord() {
    playTone(420, 560, 0.07, 'triangle', 0.06, 0);
  }

  function gameOver() {
    playTone(320, 220, 0.15, 'sawtooth', 0.08, 0);
    playTone(220, 110, 0.25, 'sawtooth', 0.08, 0.14);
  }

  function uiTick() {
    playTone(680, 720, 0.04, 'sine', 0.05, 0);
  }

  function syncMuteButtons() {
    var muted = isMuted();
    document.querySelectorAll('.arcade-mute-btn').forEach(function (btn) {
      btn.setAttribute('aria-pressed', muted ? 'true' : 'false');
      btn.classList.toggle('is-muted', muted);
      btn.textContent = muted ? 'sfx: muted' : 'sfx: on';
    });
  }

  function initMuteButtons() {
    syncMuteButtons();
    document.querySelectorAll('.arcade-mute-btn').forEach(function (btn) {
      if (btn.getAttribute('data-audio-bound') === '1') return;
      btn.setAttribute('data-audio-bound', '1');
      btn.addEventListener('click', function () {
        toggleMute();
      });
    });
  }

  window.laszerAudio = {
    isMuted: isMuted,
    setMuted: setMuted,
    toggleMute: toggleMute,
    zap: zap,
    hit: hit,
    shieldHit: shieldHit,
    pickup: pickup,
    combo: combo,
    roundClear: roundClear,
    submitWord: submitWord,
    gameOver: gameOver,
    uiTick: uiTick
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initMuteButtons);
  } else {
    initMuteButtons();
  }
})();
