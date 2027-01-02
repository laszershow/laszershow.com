/**
 * Shared leaderboard, play-token, callsign, and local stats bridge (laszer//cade).
 *
 * Exposes `window.LaszerLeaderboard` so every cabinet can request signed
 * anti-replay play tokens, submit scores, refresh top-N leaderboard tables,
 * and track lightweight local play history without cookies.
 *
 * localStorage keys:
 * - `laszercade_callsign`: Guest player callsign (3–16 chars).
 * - `laszercade_local_stats_v1`: Per-game local play counts and best scores.
 */
(function () {
  'use strict';

  var CALLSIGN_KEY = 'laszercade_callsign';
  var LOCAL_STATS_KEY = 'laszercade_local_stats_v1';
  var panel = document.getElementById('arcade-leaderboard');
  var listEl = document.getElementById('lb-list');
  var scopeEl = document.getElementById('lb-scope');
  var callsignEl = document.getElementById('lb-callsign');
  var lobbyCallsignEl = document.getElementById('lobby-callsign');
  var activePlayTokens = {};

  function getCallsign() {
    try {
      return window.localStorage.getItem(CALLSIGN_KEY) || '';
    } catch (e) {
      return '';
    }
  }

  function setCallsign(name) {
    if (!name) return;
    try {
      window.localStorage.setItem(CALLSIGN_KEY, name);
    } catch (e) {}
    if (callsignEl) {
      callsignEl.textContent = name;
    }
    if (lobbyCallsignEl && !lobbyCallsignEl.textContent.trim().startsWith('@')) {
      lobbyCallsignEl.textContent = name;
    }
  }

  function loadLocalStats() {
    try {
      var raw = window.localStorage.getItem(LOCAL_STATS_KEY);
      if (!raw) return { gamesPlayed: 0, bestByGame: {}, lastDailyDate: '', dailyStreak: 0 };
      var parsed = JSON.parse(raw);
      return {
        gamesPlayed: Number(parsed.gamesPlayed) || 0,
        bestByGame: parsed.bestByGame && typeof parsed.bestByGame === 'object' ? parsed.bestByGame : {},
        lastDailyDate: typeof parsed.lastDailyDate === 'string' ? parsed.lastDailyDate : '',
        dailyStreak: Number(parsed.dailyStreak) || 0
      };
    } catch (e) {
      return { gamesPlayed: 0, bestByGame: {}, lastDailyDate: '', dailyStreak: 0 };
    }
  }

  function saveLocalStats(stats) {
    try {
      window.localStorage.setItem(LOCAL_STATS_KEY, JSON.stringify(stats));
    } catch (e) {}
  }

  function recordLocalRun(slug, score, puzzleDate) {
    if (!slug) return;
    var stats = loadLocalStats();
    stats.gamesPlayed += 1;
    var numericScore = Number(score) || 0;
    if (numericScore > (Number(stats.bestByGame[slug]) || 0)) {
      stats.bestByGame[slug] = numericScore;
    }
    if (puzzleDate) {
      if (stats.lastDailyDate !== puzzleDate) {
        if (stats.lastDailyDate) {
          var prev = new Date(stats.lastDailyDate + 'T00:00:00Z');
          var curr = new Date(puzzleDate + 'T00:00:00Z');
          var diffDays = Math.round((curr - prev) / 86400000);
          stats.dailyStreak = diffDays === 1 ? stats.dailyStreak + 1 : 1;
        } else {
          stats.dailyStreak = 1;
        }
        stats.lastDailyDate = puzzleDate;
      }
    }
    saveLocalStats(stats);
    renderLobbyPlayerCard();
  }

  function renderLobbyPlayerCard() {
    var card = document.getElementById('arcade-player-card');
    if (!card) return;
    var stats = loadLocalStats();
    var runsEl = document.getElementById('lobby-stat-runs');
    var streakEl = document.getElementById('lobby-stat-streak');
    var bestsEl = document.getElementById('lobby-stat-bests');
    if (runsEl) runsEl.textContent = String(stats.gamesPlayed);
    if (streakEl) streakEl.textContent = String(stats.dailyStreak);
    if (bestsEl) {
      var keys = Object.keys(stats.bestByGame);
      if (!keys.length) {
        bestsEl.textContent = 'not played yet';
      } else {
        bestsEl.textContent = keys
          .sort()
          .map(function (k) { return k + ': ' + stats.bestByGame[k]; })
          .join(' · ');
      }
    }
  }

  function rerollCallsign(btn) {
    if (!window.fetch) return Promise.resolve('');
    var url = (btn && btn.getAttribute('data-reroll-url')) || '/laszercade/api/callsign/reroll/';
    if (btn) btn.disabled = true;
    return fetch(url, {
      method: 'POST',
      headers: { Accept: 'application/json' }
    })
      .then(function (resp) { return resp.ok ? resp.json() : null; })
      .then(function (data) {
        if (data && data.callsign) {
          setCallsign(data.callsign);
          return data.callsign;
        }
        return '';
      })
      .catch(function () { return ''; })
      .finally(function () {
        if (btn) btn.disabled = false;
      });
  }

  function updateScope(mode, dateStr, isDaily) {
    if (!scopeEl) return;
    var modeLabel = (mode || 'default').toUpperCase();
    if (isDaily || dateStr) {
      scopeEl.textContent = 'DAILY BOARD // ' + modeLabel + (dateStr ? ' // ' + dateStr : '');
    } else if (mode && mode !== 'default') {
      scopeEl.textContent = 'ALL-TIME BOARD // ' + modeLabel;
    } else {
      scopeEl.textContent = 'ALL-TIME HIGH SCORES';
    }
  }

  function renderEntries(entries) {
    if (!listEl) return;
    var currentCallsign = getCallsign();
    listEl.innerHTML = '';

    if (!entries || !entries.length) {
      var empty = document.createElement('li');
      empty.className = 'lb-empty arcade-mono';
      empty.textContent = 'no scores on the board yet — claim #1!';
      listEl.appendChild(empty);
      return;
    }

    entries.forEach(function (row) {
      var li = document.createElement('li');
      li.className = 'lb-row';
      if (row.rank <= 3) li.classList.add('lb-rank-' + row.rank);
      if (currentCallsign && row.player_name === currentCallsign) {
        li.classList.add('is-you');
      }

      var rankSpan = document.createElement('span');
      rankSpan.className = 'lb-rank arcade-mono';
      rankSpan.textContent = '#' + row.rank;

      var playerSpan = document.createElement('span');
      playerSpan.className = 'lb-player arcade-mono';
      playerSpan.textContent = row.player_name;
      if (currentCallsign && row.player_name === currentCallsign) {
        var youTag = document.createElement('span');
        youTag.className = 'lb-you-tag';
        youTag.textContent = 'YOU';
        playerSpan.appendChild(document.createTextNode(' '));
        playerSpan.appendChild(youTag);
      }

      var dateSpan = document.createElement('span');
      dateSpan.className = 'lb-date arcade-mono';
      dateSpan.textContent = row.recorded_at || '';

      var scoreSpan = document.createElement('span');
      scoreSpan.className = 'lb-score arcade-mono';
      scoreSpan.textContent = String(row.score);

      li.appendChild(rankSpan);
      li.appendChild(playerSpan);
      li.appendChild(dateSpan);
      li.appendChild(scoreSpan);
      listEl.appendChild(li);
    });
  }

  function buildApiUrl(slug, mode, dateStr) {
    var base = panel && panel.getAttribute('data-game-slug') === slug
      ? panel.getAttribute('data-api-url')
      : '/laszercade/api/leaderboard/' + encodeURIComponent(slug) + '/';
    var params = [];
    if (mode) params.push('mode=' + encodeURIComponent(mode));
    if (dateStr) params.push('date=' + encodeURIComponent(dateStr));
    return params.length ? base + '?' + params.join('&') : base;
  }

  function load(slug, mode, dateStr) {
    if (!panel || panel.getAttribute('data-game-slug') !== slug) {
      return Promise.resolve();
    }
    var url = buildApiUrl(slug, mode, dateStr);
    return fetch(url, { headers: { Accept: 'application/json' } })
      .then(function (resp) { return resp.ok ? resp.json() : null; })
      .then(function (data) {
        if (!data) return;
        updateScope(data.mode, data.puzzle_date, data.is_daily);
        renderEntries(data.entries);
      })
      .catch(function () {});
  }

  function render(slug, mode, entries, dateStr) {
    if (!panel || panel.getAttribute('data-game-slug') !== slug) {
      return;
    }
    updateScope(mode, dateStr, Boolean(dateStr));
    renderEntries(entries);
  }

  function startRun(slug, mode) {
    if (!slug || !window.fetch) {
      return Promise.resolve('');
    }
    var url = '/laszercade/api/play-token/' + encodeURIComponent(slug) + '/';
    return fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json'
      },
      body: JSON.stringify({ mode: mode || 'default' })
    })
      .then(function (resp) { return resp.ok ? resp.json() : null; })
      .then(function (data) {
        if (data && data.token) {
          activePlayTokens[slug] = data.token;
          return data.token;
        }
        return '';
      })
      .catch(function () { return ''; });
  }

  function submit(slug, score, mode) {
    if (!slug || !score || score <= 0 || !window.fetch) {
      return Promise.resolve();
    }
    var token = activePlayTokens[slug] || '';
    activePlayTokens[slug] = '';
    var url = buildApiUrl(slug);
    return fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json'
      },
      body: JSON.stringify({
        score: score,
        mode: mode || 'default',
        player_name: getCallsign(),
        play_token: token
      })
    })
      .then(function (resp) { return resp.ok ? resp.json() : null; })
      .then(function (data) {
        if (!data) return;
        if (data.player_name) {
          setCallsign(data.player_name);
        }
        recordLocalRun(slug, score, data.puzzle_date || '');
        if (panel && panel.getAttribute('data-game-slug') === slug && Array.isArray(data.entries)) {
          updateScope(data.mode, data.puzzle_date, data.is_daily);
          renderEntries(data.entries);
        }
      })
      .catch(function () {});
  }

  window.laszerLeaderboard = {
    getCallsign: getCallsign,
    setCallsign: setCallsign,
    recordLocalRun: recordLocalRun,
    rerollCallsign: rerollCallsign,
    load: load,
    render: render,
    startRun: startRun,
    submit: submit
  };

  // Display stored guest callsign immediately on load
  var existing = getCallsign();
  if (existing && callsignEl && callsignEl.textContent.trim() === 'assigned on first run') {
    callsignEl.textContent = existing;
  }
  if (existing && lobbyCallsignEl && lobbyCallsignEl.textContent.trim() === 'GUEST (UNASSIGNED)') {
    lobbyCallsignEl.textContent = existing;
  }
  renderLobbyPlayerCard();

  ['lb-reroll-btn', 'lobby-reroll-btn'].forEach(function (btnId) {
    var btn = document.getElementById(btnId);
    if (btn) {
      btn.addEventListener('click', function () {
        rerollCallsign(btn);
      });
    }
  });
})();
