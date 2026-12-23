(function () {
  'use strict';

  var app = document.getElementById('cipher-shift-app');
  if (!app) {
    return;
  }

  var MAX_ATTEMPTS = 5;
  var dailyUrl = app.getAttribute('data-daily-url');
  var submitUrl = app.getAttribute('data-submit-url');

  var tabs = app.querySelectorAll('.cs-tab');
  var metaEl = document.getElementById('csh-puzzle-meta');
  var descEl = document.getElementById('csh-mode-desc');
  var hintsBar = document.getElementById('csh-hints-bar');
  var hintsList = document.getElementById('csh-hints-list');
  var peakScoreEl = document.getElementById('csh-peak-score');
  var triesLeftEl = document.getElementById('csh-tries-left');
  var pointRangeEl = document.getElementById('csh-point-range');
  var boardEl = document.getElementById('csh-board');
  var formEl = document.getElementById('csh-form');
  var inputEl = document.getElementById('csh-input');
  var submitBtn = document.getElementById('csh-submit-btn');
  var feedbackEl = document.getElementById('csh-feedback');
  var revealEl = document.getElementById('csh-reveal');
  var revealSummaryEl = document.getElementById('csh-reveal-summary');
  var sharePreviewEl = document.getElementById('csh-share-preview');
  var bestWordEl = document.getElementById('csh-best-word');
  var alphabetGridEl = document.getElementById('csh-alphabet-grid');
  var shareBtn = document.getElementById('csh-share-btn');

  var SHIFT_SYMBOLS = {
    up: '▲',
    down: '▼',
    neutral: '='
  };

  var SHIFT_LABELS = {
    up: 'higher than tile above',
    down: 'lower than tile above',
    neutral: 'equal to tile above'
  };

  var state = {
    difficulty: 'normal',
    date: '',
    puzzleNumber: 1,
    guesses: [],
    results: [],
    peakScore: null,
    bestWordPlayed: '',
    completed: false,
    reveal: null,
    submitting: false
  };

  function storageKey(dateStr, difficulty) {
    return 'laszercade_cipher_shift_v1_' + dateStr + '_' + difficulty;
  }

  function loadSavedGuesses(dateStr, difficulty) {
    try {
      var raw = window.localStorage.getItem(storageKey(dateStr, difficulty));
      if (!raw) return [];
      var parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed.slice(0, MAX_ATTEMPTS) : [];
    } catch (e) {
      return [];
    }
  }

  function saveGuesses(dateStr, difficulty, guesses) {
    try {
      window.localStorage.setItem(storageKey(dateStr, difficulty), JSON.stringify(guesses));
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
      var peakTagEl = rowEl.querySelector('.csh-peak-tag');
      var entry = state.results[rowIdx];

      rowEl.classList.toggle('is-filled', Boolean(entry));
      rowEl.classList.toggle('is-active-row', !state.completed && rowIdx === state.results.length);
      rowEl.classList.toggle('is-peak', Boolean(entry && entry.is_peak));

      if (peakTagEl) {
        peakTagEl.classList.toggle('is-hidden', !(entry && entry.is_peak));
      }

      tiles.forEach(function (tileEl, colIdx) {
        var letterEl = tileEl.querySelector('.cs-tile-letter');
        var ptsEl = tileEl.querySelector('.cs-tile-pts');
        tileEl.classList.remove('is-high', 'is-trap', 'is-shift-up', 'is-shift-down', 'is-shift-neutral');
        tileEl.removeAttribute('aria-label');

        if (entry) {
          var ch = entry.word[colIdx] || '';
          var shift = (entry.shifts && entry.shifts[colIdx]) || 'neutral';
          var symbol = rowIdx === 0 ? '•' : (SHIFT_SYMBOLS[shift] || '=');

          letterEl.textContent = ch;
          tileEl.classList.add('is-shift-' + shift);

          if (breakdowns && breakdowns[rowIdx]) {
            var val = breakdowns[rowIdx].letters[colIdx].value;
            ptsEl.textContent = symbol + ' ' + formatSigned(val);
            if (val >= 20) tileEl.classList.add('is-high');
            if (val < 0) tileEl.classList.add('is-trap');
            tileEl.setAttribute(
              'aria-label',
              ch + ': ' + (rowIdx === 0 ? 'row 1 anchor' : SHIFT_LABELS[shift]) + ', ' + formatSigned(val) + ' points'
            );
          } else {
            ptsEl.textContent = symbol;
            tileEl.setAttribute(
              'aria-label',
              ch + ': ' + (rowIdx === 0 ? 'row 1 anchor' : SHIFT_LABELS[shift])
            );
          }
        } else {
          letterEl.textContent = '';
          ptsEl.textContent = '';
        }
      });

      scoreValEl.textContent = entry ? formatSigned(entry.score) : '—';
    });

    peakScoreEl.textContent = state.peakScore === null ? '—' : formatSigned(state.peakScore);
    triesLeftEl.textContent = (MAX_ATTEMPTS - state.results.length) + ' / ' + MAX_ATTEMPTS;

    inputEl.disabled = state.completed || state.submitting;
    submitBtn.disabled = state.completed || state.submitting;
    formEl.classList.toggle('is-hidden', state.completed);
  }

  function buildShareText() {
    var lines = [
      'laszer//cade · cipher shift #' + state.puzzleNumber + ' (' + state.difficulty + ')',
      ''
    ];
    state.results.forEach(function (item, idx) {
      var arrows = (item.shifts || [])
        .map(function (s) {
          if (idx === 0) return '•';
          return SHIFT_SYMBOLS[s] || '=';
        })
        .join('');
      var peakMark = item.is_peak ? ' ★' : '';
      lines.push('[' + (idx + 1) + '] ' + arrows + '  ' + formatSigned(item.score) + ' pts' + peakMark);
    });
    lines.push('');
    lines.push('peak word: ' + formatSigned(state.peakScore || 0) + ' pts');
    lines.push('https://laszershow.com/laszercade/cipher-shift/');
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
      'peak word: ' +
      state.bestWordPlayed +
      ' (' +
      formatSigned(state.peakScore) +
      ' pts) on the ' +
      state.difficulty +
      ' cipher.';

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
        state.peakScore = data.peak_score;
        state.bestWordPlayed = data.best_word_played || '';
        state.completed = Boolean(data.completed);
        state.reveal = data.reveal || null;

        saveGuesses(state.date, state.difficulty, state.guesses);
        setFeedback('', false);

        if (data.player_name && window.laszerLeaderboard) {
          window.laszerLeaderboard.setCallsign(data.player_name);
        }

        if (data.leaderboard && window.laszerLeaderboard) {
          window.laszerLeaderboard.render('cipher-shift', state.difficulty, data.leaderboard, data.date);
        }

        if (!isRestoring) {
          if (state.guesses.length === 1 && typeof window.laszerTrack === 'function') {
            window.laszerTrack('game_start', 'cipher_shift');
          }
          if (state.completed && typeof window.laszerTrack === 'function') {
            window.laszerTrack('game_over', 'cipher_shift');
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
    state.peakScore = null;
    state.bestWordPlayed = '';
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
        metaEl.textContent = 'DAILY #' + data.puzzle_number + ' // ' + data.difficulty_label.toUpperCase() + ' // ' + data.date;
        descEl.textContent = data.description;
        pointRangeEl.textContent = data.range_label;
        renderHints(data.hints);

        if (window.laszerLeaderboard) {
          window.laszerLeaderboard.load('cipher-shift', difficulty, data.date);
        }

        var saved = loadSavedGuesses(data.date, difficulty);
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
        shareBtn.textContent = 'copied!';
        setFeedback('share card copied to clipboard!', false);
        setTimeout(function () {
          shareBtn.textContent = 'copy share card';
        }, 1800);
      })
      .catch(function () {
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
