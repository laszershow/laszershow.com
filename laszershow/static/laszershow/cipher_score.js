/**
 * Cipher Score — daily 5-letter word-scoring puzzle client (laszer//cade).
 *
 * Gameplay & scoring:
 * - Players get 5 attempts to score as high as possible using the daily letter
 *   weights across Normal, Hard, and Expert modes.
 * - Guesses are validated and scored server-side via `data-daily-url` and
 *   `data-submit-url`.
 *
 * localStorage keys:
 * - `laszercade_cipher_score_v2_<YYYY-MM-DD>_<difficulty>[_r<seedRev>]`:
 *   Saved guess array for the active puzzle date/difficulty/seed revision.
 * - `laszercade_callsign`: Shared guest callsign for leaderboard submissions.
 */
(function () {
  'use strict';

  var app = document.getElementById('cipher-score-app');
  if (!app) {
    return;
  }

  var MAX_ATTEMPTS = 5;
  var dailyUrl = app.getAttribute('data-daily-url');
  var submitUrl = app.getAttribute('data-submit-url');

  var tabs = app.querySelectorAll('.cs-tab');
  var metaEl = document.getElementById('cs-puzzle-meta');
  var descEl = document.getElementById('cs-mode-desc');
  var hintsBar = document.getElementById('cs-hints-bar');
  var hintsList = document.getElementById('cs-hints-list');
  var totalScoreEl = document.getElementById('cs-total-score');
  var triesLeftEl = document.getElementById('cs-tries-left');
  var pointRangeEl = document.getElementById('cs-point-range');
  var boardEl = document.getElementById('cs-board');
  var formEl = document.getElementById('cs-form');
  var inputEl = document.getElementById('cs-input');
  var submitBtn = document.getElementById('cs-submit-btn');
  var feedbackEl = document.getElementById('cs-feedback');
  var revealEl = document.getElementById('cs-reveal');
  var revealSummaryEl = document.getElementById('cs-reveal-summary');
  var sharePreviewEl = document.getElementById('cs-share-preview');
  var bestWordEl = document.getElementById('cs-best-word');
  var alphabetGridEl = document.getElementById('cs-alphabet-grid');
  var shareBtn = document.getElementById('cs-share-btn');

  var state = {
    difficulty: 'normal',
    date: '',
    puzzleNumber: 1,
    seedRevision: 0,
    guesses: [],
    results: [],
    totalScore: 0,
    completed: false,
    reveal: null,
    submitting: false
  };

  function storageKey(dateStr, difficulty, seedRevision) {
    var suffix = seedRevision ? '_r' + seedRevision : '';
    return 'laszercade_cipher_score_v2_' + dateStr + '_' + difficulty + suffix;
  }

  function loadSavedGuesses(dateStr, difficulty, seedRevision) {
    try {
      var raw = window.localStorage.getItem(storageKey(dateStr, difficulty, seedRevision));
      if (!raw) return [];
      var parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed.slice(0, MAX_ATTEMPTS) : [];
    } catch (e) {
      return [];
    }
  }

  function saveGuesses(dateStr, difficulty, guesses, seedRevision) {
    try {
      window.localStorage.setItem(storageKey(dateStr, difficulty, seedRevision), JSON.stringify(guesses));
    } catch (e) {
      // Ignore storage errors in private browsing
    }
  }

  function getStoredCallsign() {
    if (window.laszerLeaderboard && typeof window.laszerLeaderboard.getCallsign === 'function') {
      return window.laszerLeaderboard.getCallsign();
    }
    try {
      return window.localStorage.getItem('laszercade_callsign') || '';
    } catch (e) {
      return '';
    }
  }

  function formatSigned(val) {
    return val > 0 ? '+' + val : String(val);
  }

  function setFeedback(msg, isError) {
    feedbackEl.textContent = msg || '';
    feedbackEl.classList.toggle('is-error', Boolean(isError));
  }

  function renderHints(hints) {
    var keys = hints ? Object.keys(hints) : [];
    if (!keys.length) {
      hintsBar.classList.add('is-hidden');
      hintsList.innerHTML = '';
      return;
    }
    hintsBar.classList.remove('is-hidden');
    hintsList.innerHTML = '';
    keys.sort().forEach(function (letter) {
      var pill = document.createElement('span');
      pill.className = 'cs-hint-pill arcade-mono';
      pill.textContent = letter + ' = ' + formatSigned(hints[letter]);
      hintsList.appendChild(pill);
    });
  }

  function renderBoard() {
    var rows = boardEl.querySelectorAll('.cs-row');
    var breakdowns = state.reveal && state.reveal.word_breakdowns ? state.reveal.word_breakdowns : null;

    rows.forEach(function (rowEl, rowIdx) {
      var tiles = rowEl.querySelectorAll('.cs-tile');
      var scoreValEl = rowEl.querySelector('.cs-row-score-val');
      var entry = state.results[rowIdx];

      rowEl.classList.toggle('is-filled', Boolean(entry));
      rowEl.classList.toggle('is-active-row', !state.completed && rowIdx === state.results.length);

      tiles.forEach(function (tileEl, colIdx) {
        var letterEl = tileEl.querySelector('.cs-tile-letter');
        var ptsEl = tileEl.querySelector('.cs-tile-pts');
        tileEl.classList.remove('is-high', 'is-trap');

        if (entry) {
          letterEl.textContent = entry.word[colIdx] || '';
          if (breakdowns && breakdowns[rowIdx]) {
            var val = breakdowns[rowIdx].letters[colIdx].value;
            ptsEl.textContent = formatSigned(val);
            if (val >= 20) tileEl.classList.add('is-high');
            if (val < 0) tileEl.classList.add('is-trap');
          } else {
            ptsEl.textContent = '?';
          }
        } else {
          letterEl.textContent = '';
          ptsEl.textContent = '';
        }
      });

      scoreValEl.textContent = entry ? formatSigned(entry.score) : '—';
    });

    totalScoreEl.textContent = String(state.totalScore);
    triesLeftEl.textContent = (MAX_ATTEMPTS - state.results.length) + ' / ' + MAX_ATTEMPTS;

    inputEl.disabled = state.completed || state.submitting;
    submitBtn.disabled = state.completed || state.submitting;
    formEl.classList.toggle('is-hidden', state.completed);
  }

  function scoreBar(score) {
    if (score >= 95) return '█████';
    if (score >= 75) return '████░';
    if (score >= 55) return '███░░';
    if (score >= 30) return '██░░░';
    if (score > 0) return '█░░░░';
    return '░░░░░';
  }

  function buildShareText() {
    var lines = [
      'laszer//cade · cipher score #' + state.puzzleNumber + ' (' + state.difficulty + ')',
      ''
    ];
    state.results.forEach(function (item, idx) {
      var pts = formatSigned(item.score);
      lines.push('[' + (idx + 1) + '] ' + scoreBar(item.score) + '  ' + pts + ' pts');
    });
    lines.push('');
    lines.push('total: ' + state.totalScore + ' pts');
    lines.push('https://laszershow.com/laszercade/cipher-score/');
    return lines.join('\n');
  }

  function renderReveal() {
    if (!state.completed || !state.reveal) {
      revealEl.classList.add('is-hidden');
      return;
    }

    revealEl.classList.remove('is-hidden');
    var rev = state.reveal;
    var best = rev.best_word;
    revealSummaryEl.textContent =
      'final total: ' + state.totalScore + ' pts across ' + MAX_ATTEMPTS + ' words (' + state.difficulty + ' cipher).';

    if (sharePreviewEl) {
      sharePreviewEl.textContent = buildShareText();
    }

    if (best && best.word) {
      bestWordEl.textContent =
        "today's highest-value single word: " +
        best.word +
        ' (' +
        formatSigned(best.score) +
        ' pts) · try another difficulty or come back tomorrow!';
    }

    var usedLetters = {};
    state.guesses.forEach(function (w) {
      for (var i = 0; i < w.length; i++) {
        usedLetters[w[i]] = true;
      }
    });

    alphabetGridEl.innerHTML = '';
    Object.keys(rev.letter_values)
      .sort()
      .forEach(function (ch) {
        var val = rev.letter_values[ch];
        var cell = document.createElement('div');
        cell.className = 'cs-alpha-cell arcade-mono';
        if (val >= 20) cell.classList.add('is-high');
        if (val < 0) cell.classList.add('is-trap');
        if (usedLetters[ch]) cell.classList.add('is-used');

        var letterSpan = document.createElement('span');
        letterSpan.className = 'cs-alpha-letter';
        letterSpan.textContent = ch;

        var valSpan = document.createElement('span');
        valSpan.className = 'cs-alpha-val';
        valSpan.textContent = formatSigned(val);

        cell.appendChild(letterSpan);
        cell.appendChild(valSpan);
        alphabetGridEl.appendChild(cell);
      });
  }

  function copyWithFallback(text) {
    if (navigator.clipboard && window.isSecureContext && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).catch(function () {
        return legacyCopy(text);
      });
    }
    return Promise.resolve(legacyCopy(text));
  }

  function legacyCopy(text) {
    var area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-9999px';
    area.style.left = '-9999px';
    document.body.appendChild(area);
    area.focus();
    area.select();
    area.setSelectionRange(0, area.value.length);
    var ok = false;
    try {
      ok = document.execCommand('copy');
    } catch (e) {
      ok = false;
    }
    document.body.removeChild(area);
    if (!ok) {
      throw new Error('copy_failed');
    }
  }

  function submitGuesses(guessesList, isRestoring) {
    state.submitting = true;
    renderBoard();

    return fetch(submitUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json'
      },
      body: JSON.stringify({
        difficulty: state.difficulty,
        guesses: guessesList,
        player_name: getStoredCallsign(),
        record_score: !isRestoring
      })
    })
      .then(function (resp) {
        return resp.json().then(function (data) {
          return { ok: resp.ok, data: data };
        });
      })
      .then(function (res) {
        if (!res.ok) {
          setFeedback(res.data.error || 'could not submit that word.', true);
          return false;
        }
        var data = res.data;
        state.date = data.date;
        state.puzzleNumber = data.puzzle_number;
        state.guesses = data.results.map(function (r) { return r.word; });
        state.results = data.results;
        state.totalScore = data.total_score;
        state.completed = Boolean(data.completed);
        state.reveal = data.reveal || null;

        saveGuesses(state.date, state.difficulty, state.guesses, state.seedRevision);
        setFeedback('', false);

        if (data.player_name && window.laszerLeaderboard) {
          window.laszerLeaderboard.setCallsign(data.player_name);
        }

        if (data.leaderboard && window.laszerLeaderboard) {
          window.laszerLeaderboard.render('cipher-score', state.difficulty, data.leaderboard, data.date);
        }

        if (!isRestoring) {
          if (state.guesses.length === 1 && typeof window.laszerTrack === 'function') {
            window.laszerTrack('game_start', 'cipher_score');
          }
          if (state.completed && typeof window.laszerTrack === 'function') {
            window.laszerTrack('game_over', 'cipher_score');
          }
        }
        return true;
      })
      .catch(function () {
        setFeedback('network error — please try again.', true);
        return false;
      })
      .finally(function () {
        state.submitting = false;
        renderBoard();
        renderReveal();
      });
  }

  function loadDifficulty(difficulty) {
    state.difficulty = difficulty;
    state.guesses = [];
    state.results = [];
    state.totalScore = 0;
    state.completed = false;
    state.reveal = null;
    setFeedback('', false);

    tabs.forEach(function (tab) {
      var active = tab.getAttribute('data-difficulty') === difficulty;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-selected', active ? 'true' : 'false');
    });

    renderBoard();
    renderReveal();

    fetch(dailyUrl + '?difficulty=' + encodeURIComponent(difficulty), {
      headers: { Accept: 'application/json' }
    })
      .then(function (resp) {
        return resp.json();
      })
      .then(function (data) {
        state.date = data.date;
        state.puzzleNumber = data.puzzle_number;
        state.seedRevision = Number(data.seed_revision) || 0;
        metaEl.textContent = 'DAILY #' + data.puzzle_number + ' // ' + data.difficulty_label.toUpperCase() + ' // ' + data.date;
        descEl.textContent = data.description;
        pointRangeEl.textContent = data.range_label;
        renderHints(data.hints);

        if (window.laszerLeaderboard) {
          window.laszerLeaderboard.load('cipher-score', difficulty, data.date);
        }

        var saved = loadSavedGuesses(data.date, difficulty, state.seedRevision);
        if (saved.length > 0) {
          submitGuesses(saved, true);
        } else {
          renderBoard();
        }
      })
      .catch(function () {
        metaEl.textContent = 'DAILY CIPHER OFFLINE';
        setFeedback('failed to load daily puzzle metadata.', true);
      });
  }

  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      var diff = tab.getAttribute('data-difficulty');
      if (diff && diff !== state.difficulty) {
        loadDifficulty(diff);
      }
    });
  });

  inputEl.addEventListener('input', function () {
    inputEl.value = inputEl.value.replace(/[^a-zA-Z]/g, '').toUpperCase().slice(0, 5);
  });

  formEl.addEventListener('submit', function (evt) {
    evt.preventDefault();
    if (state.completed || state.submitting) {
      return;
    }
    var word = (inputEl.value || '').trim().toUpperCase();
    if (word.length !== 5) {
      setFeedback('enter a full 5-letter word.', true);
      inputEl.focus();
      return;
    }
    if (state.guesses.indexOf(word) !== -1) {
      setFeedback(word + ' was already used — repeat words are disabled!', true);
      inputEl.select();
      return;
    }

    var nextGuesses = state.guesses.concat([word]);
    submitGuesses(nextGuesses, false).then(function (ok) {
      if (ok) {
        inputEl.value = '';
        if (!state.completed) {
          inputEl.focus();
        }
      }
    });
  });

  shareBtn.addEventListener('click', function () {
    var text = buildShareText();
    copyWithFallback(text)
      .then(function () {
        shareBtn.textContent = 'copied to clipboard!';
        setFeedback('Share card copied to clipboard!', false);
        setTimeout(function () {
          shareBtn.textContent = 'share results';
        }, 1800);
      })
      .catch(function () {
        // Select preview text so the user can press Ctrl+C / Cmd+C effortlessly
        if (sharePreviewEl && window.getSelection) {
          var range = document.createRange();
          range.selectNodeContents(sharePreviewEl);
          var sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
        }
        setFeedback('share card selected below — press ctrl+c / cmd+c to copy!', false);
      });
  });

  loadDifficulty('normal');
})();
