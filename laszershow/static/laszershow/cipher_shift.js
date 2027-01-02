/**
 * Cipher Shift — daily 5-letter word-scoring puzzle client (laszer//cade).
 *
 * Gameplay & scoring:
 * - Players get 5 attempts to maximize total letter score against the daily
 *   A–Z value table (Normal, Hard, and Expert difficulties, plus archive dates).
 * - Server endpoints (`data-daily-url`, `data-submit-url`) validate words,
 *   compute scores, and return hierarchy/percentile hints.
 *
 * localStorage keys:
 * - `laszercade_cipher_shift_v2_<YYYY-MM-DD>_<difficulty>[_r<seedRev>]`:
 *   Saved guess array for the active puzzle date/difficulty/seed revision.
 * - `laszercade_callsign`: Shared guest callsign for leaderboard submissions.
 */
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
  var hierarchyBar = document.getElementById('csh-hierarchy-bar');
  var hierarchyList = document.getElementById('csh-hierarchy-list');
  var peakScoreEl = document.getElementById('csh-peak-score');
  var peakRankEl = document.getElementById('csh-peak-rank');
  var triesLeftEl = document.getElementById('csh-tries-left');
  var boardEl = document.getElementById('csh-board');
  var inputDockEl = document.getElementById('csh-input-dock');
  var inputLabelEl = document.getElementById('csh-input-label');
  var startCueEl = document.getElementById('csh-start-cue');
  var formEl = document.getElementById('csh-form');
  var inputEl = document.getElementById('csh-input');
  var submitBtn = document.getElementById('csh-submit-btn');
  var feedbackEl = document.getElementById('csh-feedback');
  var revealEl = document.getElementById('csh-reveal');
  var revealSummaryEl = document.getElementById('csh-reveal-summary');
  var sharePreviewEl = document.getElementById('csh-share-preview');
  var bestWordEl = document.getElementById('csh-best-word');
  var alphabetGridEl = document.getElementById('csh-alphabet-grid');
  var sortBtn = document.getElementById('csh-sort-btn');
  var shareBtn = document.getElementById('csh-share-btn');
  var prevDayBtn = document.getElementById('csh-prev-day');
  var nextDayBtn = document.getElementById('csh-next-day');
  var datePickerEl = document.getElementById('csh-date-picker');
  var todayBtn = document.getElementById('csh-today-btn');
  var archiveBadgeEl = document.getElementById('csh-archive-badge');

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
    selectedDate: '',
    minDate: '',
    maxDate: '',
    isArchive: false,
    puzzleNumber: 1,
    seedRevision: 0,
    guesses: [],
    results: [],
    peakScore: null,
    peakTopPercent: null,
    peakRank: null,
    totalWords: 0,
    bestWordPlayed: '',
    showHierarchy: true,
    hierarchy: [],
    completed: false,
    reveal: null,
    revealSort: 'value',
    submitting: false
  };

  function storageKey(dateStr, difficulty, seedRevision) {
    var suffix = seedRevision ? '_r' + seedRevision : '';
    return 'laszercade_cipher_shift_v2_' + dateStr + '_' + difficulty + suffix;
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

  function formatTopPercent(topPct, rank) {
    if (rank === 1) return '#1 BEST';
    if (typeof topPct !== 'number') return '';
    return 'top ' + topPct + '%';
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
      pill.textContent = letter + ' = ' + hints[letter];
      hintsList.appendChild(pill);
    });
  }

  function renderHierarchy() {
    if (!hierarchyBar || !hierarchyList) {
      return;
    }
    if (!state.showHierarchy || !state.hierarchy || !state.hierarchy.length) {
      hierarchyBar.classList.add('is-hidden');
      hierarchyList.innerHTML = '';
      return;
    }
    hierarchyBar.classList.remove('is-hidden');
    hierarchyList.innerHTML = '';
    state.hierarchy.forEach(function (chain, idx) {
      if (idx > 0) {
        var sep = document.createElement('span');
        sep.className = 'csh-hierarchy-sep';
        sep.setAttribute('aria-hidden', 'true');
        sep.textContent = '|';
        hierarchyList.appendChild(sep);
      }
      var chip = document.createElement('span');
      chip.className = 'csh-hierarchy-chain';
      chip.textContent = chain;
      hierarchyList.appendChild(chip);
    });
  }

  function renderBoard() {
    var rows = boardEl.querySelectorAll('.cs-row');
    var breakdowns = state.reveal && state.reveal.word_breakdowns ? state.reveal.word_breakdowns : null;

    boardEl.classList.toggle('is-hidden', state.results.length === 0);

    var awaitingFirst = state.results.length === 0 && !state.completed;
    if (inputDockEl) {
      inputDockEl.classList.toggle('is-awaiting-first', awaitingFirst);
    }
    if (startCueEl) {
      startCueEl.classList.toggle('is-hidden', !awaitingFirst);
    }
    if (inputLabelEl) {
      if (state.completed) {
        inputLabelEl.textContent = '✓ puzzle complete';
      } else {
        var nextTry = Math.min(MAX_ATTEMPTS, state.results.length + 1);
        inputLabelEl.textContent = '▶ enter guess ' + nextTry + ' of ' + MAX_ATTEMPTS + ' (5-letter word)';
      }
    }

    rows.forEach(function (rowEl, rowIdx) {
      var tiles = rowEl.querySelectorAll('.cs-tile');
      var scoreValEl = rowEl.querySelector('.cs-row-score-val');
      var rankEl = rowEl.querySelector('.csh-row-rank');
      var peakTagEl = rowEl.querySelector('.csh-peak-tag');
      var entry = state.results[rowIdx];

      rowEl.classList.toggle('is-hidden', !entry);
      rowEl.classList.toggle('is-filled', Boolean(entry));
      rowEl.classList.toggle('is-active-row', !state.completed && rowIdx === state.results.length);
      rowEl.classList.toggle('is-peak', Boolean(entry && entry.is_peak));

      if (peakTagEl) {
        peakTagEl.classList.toggle('is-hidden', !(entry && entry.is_peak));
      }

      if (rankEl) {
        rankEl.textContent = entry ? formatTopPercent(entry.top_percent, entry.rank) : '';
      }

      tiles.forEach(function (tileEl, colIdx) {
        var letterEl = tileEl.querySelector('.cs-tile-letter');
        var ptsEl = tileEl.querySelector('.cs-tile-pts');
        tileEl.classList.remove('is-high', 'is-shift-up', 'is-shift-down', 'is-shift-neutral');
        tileEl.removeAttribute('aria-label');

        if (entry) {
          var ch = entry.word[colIdx] || '';
          var shift = (entry.shifts && entry.shifts[colIdx]) || 'neutral';
          var symbol = rowIdx === 0 ? '•' : (SHIFT_SYMBOLS[shift] || '=');

          letterEl.textContent = ch;
          tileEl.classList.add('is-shift-' + shift);

          if (breakdowns && breakdowns[rowIdx]) {
            var val = breakdowns[rowIdx].letters[colIdx].value;
            ptsEl.textContent = symbol + ' ' + val;
            if (val >= 20) tileEl.classList.add('is-high');
            tileEl.setAttribute(
              'aria-label',
              ch + ': ' + (rowIdx === 0 ? 'row 1 anchor' : SHIFT_LABELS[shift]) + ', ' + val + ' points'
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

      scoreValEl.textContent = entry ? String(entry.score) : '—';
    });

    peakScoreEl.textContent = state.peakScore === null ? '—' : String(state.peakScore);
    if (peakRankEl) {
      peakRankEl.textContent = state.peakScore === null ? '—' : formatTopPercent(state.peakTopPercent, state.peakRank);
    }
    triesLeftEl.textContent = (MAX_ATTEMPTS - state.results.length) + ' / ' + MAX_ATTEMPTS;

    inputEl.disabled = state.completed || state.submitting;
    submitBtn.disabled = state.completed || state.submitting;
    formEl.classList.toggle('is-hidden', state.completed);

    renderHierarchy();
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
      var pct = formatTopPercent(item.top_percent, item.rank);
      var peakMark = item.is_peak ? ' ★' : '';
      lines.push('[' + (idx + 1) + '] ' + arrows + '  ' + item.score + ' pts (' + pct + ')' + peakMark);
    });
    lines.push('');
    lines.push('peak word: ' + (state.peakScore || 0) + ' pts (' + formatTopPercent(state.peakTopPercent, state.peakRank) + ')');
    lines.push('https://laszershow.com/laszercade/cipher-shift/');
    return lines.join('\n');
  }

  function renderAlphabetGrid() {
    if (!state.reveal || !alphabetGridEl) {
      return;
    }

    var rev = state.reveal;
    var usedLetters = {};
    state.guesses.forEach(function (w) {
      for (var i = 0; i < w.length; i++) {
        usedLetters[w[i]] = true;
      }
    });

    var letters = Object.keys(rev.letter_values);
    if (state.revealSort === 'value') {
      letters.sort(function (a, b) {
        var diff = rev.letter_values[b] - rev.letter_values[a];
        return diff !== 0 ? diff : a.localeCompare(b);
      });
    } else {
      letters.sort();
    }

    if (sortBtn) {
      sortBtn.textContent = state.revealSort === 'value' ? 'sort: value ↓' : 'sort: a–z';
    }

    alphabetGridEl.innerHTML = '';
    letters.forEach(function (ch) {
      var val = rev.letter_values[ch];
      var cell = document.createElement('div');
      cell.className = 'cs-alpha-cell arcade-mono';
      if (val >= 20) cell.classList.add('is-high');
      if (usedLetters[ch]) cell.classList.add('is-used');

      var letterSpan = document.createElement('span');
      letterSpan.className = 'cs-alpha-letter';
      letterSpan.textContent = ch;

      var valSpan = document.createElement('span');
      valSpan.className = 'cs-alpha-val';
      valSpan.textContent = String(val);

      cell.appendChild(letterSpan);
      cell.appendChild(valSpan);
      alphabetGridEl.appendChild(cell);
    });
  }

  function renderReveal() {
    if (!state.completed || !state.reveal) {
      revealEl.classList.add('is-hidden');
      return;
    }

    revealEl.classList.remove('is-hidden');
    var rev = state.reveal;
    var best = rev.best_word;
    var rankNote = state.peakRank && state.totalWords
      ? ' — rank #' + state.peakRank.toLocaleString() + ' of ' + state.totalWords.toLocaleString() + ' (' + formatTopPercent(state.peakTopPercent, state.peakRank) + ')'
      : '';
    revealSummaryEl.textContent =
      'Peak word: ' +
      state.bestWordPlayed +
      ' (' +
      state.peakScore +
      ' pts)' +
      rankNote +
      ' on the ' +
      state.difficulty +
      ' cipher.';

    if (sharePreviewEl) {
      sharePreviewEl.textContent = buildShareText();
    }

    if (best && best.word) {
      bestWordEl.textContent =
        "today's #1 highest-value word: " +
        best.word +
        ' (' +
        best.score +
        ' pts) · try another difficulty or come back tomorrow!';
    }

    renderAlphabetGrid();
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
        date: state.date || state.selectedDate || '',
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
          setFeedback(res.data.error || 'Could not submit that word.', true);
          return false;
        }
        var data = res.data;
        state.date = data.date;
        state.puzzleNumber = data.puzzle_number;
        state.guesses = data.results.map(function (r) { return r.word; });
        state.results = data.results;
        state.peakScore = data.peak_score;
        state.peakTopPercent = data.peak_top_percent;
        state.peakRank = data.peak_rank;
        state.totalWords = data.total_words || 0;
        state.bestWordPlayed = data.best_word_played || '';
        state.showHierarchy = Boolean(data.show_hierarchy);
        state.hierarchy = Array.isArray(data.hierarchy) ? data.hierarchy : [];
        state.completed = Boolean(data.completed);
        state.reveal = data.reveal || null;

        saveGuesses(state.date, state.difficulty, state.guesses, state.seedRevision);
        setFeedback('', false);

        if (data.player_name && window.laszerLeaderboard) {
          window.laszerLeaderboard.setCallsign(data.player_name);
        }

        if (data.leaderboard && window.laszerLeaderboard) {
          window.laszerLeaderboard.render('cipher-shift', state.difficulty, data.leaderboard, data.date);
        }

        if (!isRestoring) {
          if (window.laszerAudio) {
            if (state.completed) {
              window.laszerAudio.roundClear();
            } else {
              window.laszerAudio.submitWord();
            }
          }
          if (state.guesses.length === 1 && typeof window.laszerTrack === 'function') {
            window.laszerTrack('game_start', 'cipher_shift');
          }
          if (state.completed && typeof window.laszerTrack === 'function') {
            window.laszerTrack('game_over', 'cipher_shift');
          }
          if (state.completed && window.laszerLeaderboard && typeof window.laszerLeaderboard.recordLocalRun === 'function') {
            window.laszerLeaderboard.recordLocalRun('cipher-shift', state.peakScore, state.date);
          }
        }
        return true;
      })
      .catch(function () {
        setFeedback('Network error — please try again.', true);
        return false;
      })
      .finally(function () {
        state.submitting = false;
        renderBoard();
        renderReveal();
      });
  }

  function shiftIsoDate(isoDate, deltaDays) {
    var parts = isoDate.split('-').map(Number);
    var d = new Date(Date.UTC(parts[0], parts[1] - 1, parts[2] + deltaDays));
    return d.toISOString().slice(0, 10);
  }

  function updateArchiveControls() {
    if (datePickerEl && state.date) {
      datePickerEl.value = state.date;
      if (state.minDate) datePickerEl.min = state.minDate;
      if (state.maxDate) datePickerEl.max = state.maxDate;
    }
    if (prevDayBtn) {
      prevDayBtn.disabled = !state.date || (state.minDate && state.date <= state.minDate);
    }
    if (nextDayBtn) {
      nextDayBtn.disabled = !state.date || (state.maxDate && state.date >= state.maxDate);
    }
    if (todayBtn) {
      todayBtn.classList.toggle('is-hidden', !state.isArchive);
    }
    if (archiveBadgeEl) {
      archiveBadgeEl.classList.toggle('is-hidden', !state.isArchive);
      if (state.isArchive && state.date) {
        archiveBadgeEl.textContent = 'archive replay · ' + state.date;
      }
    }
  }

  function loadDifficulty(difficulty, targetDate) {
    state.difficulty = difficulty;
    if (typeof targetDate === 'string') {
      state.selectedDate = targetDate;
    }
    state.guesses = [];
    state.results = [];
    state.peakScore = null;
    state.peakTopPercent = null;
    state.peakRank = null;
    state.totalWords = 0;
    state.bestWordPlayed = '';
    state.showHierarchy = true;
    state.hierarchy = [];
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

    var url = dailyUrl + '?difficulty=' + encodeURIComponent(difficulty);
    if (state.selectedDate) {
      url += '&date=' + encodeURIComponent(state.selectedDate);
    }

    fetch(url, {
      headers: { Accept: 'application/json' }
    })
      .then(function (resp) {
        return resp.json().then(function (data) {
          return { ok: resp.ok, data: data };
        });
      })
      .then(function (res) {
        if (!res.ok) {
          setFeedback(res.data.error || 'Could not load that archive date.', true);
          return;
        }
        var data = res.data;
        state.date = data.date;
        state.minDate = data.min_date || '';
        state.maxDate = data.max_date || data.date;
        state.isArchive = Boolean(data.is_archive);
        state.puzzleNumber = data.puzzle_number;
        state.seedRevision = Number(data.seed_revision) || 0;
        state.showHierarchy = Boolean(data.show_hierarchy);
        var prefix = state.isArchive ? 'ARCHIVE #' : 'DAILY #';
        metaEl.textContent = prefix + data.puzzle_number + ' // ' + data.difficulty_label.toUpperCase() + ' // ' + data.date;
        descEl.textContent = data.description;
        renderHints(data.hints);
        updateArchiveControls();

        if (window.laszerLeaderboard) {
          window.laszerLeaderboard.load('cipher-shift', difficulty, data.date);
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
        setFeedback('Failed to load daily puzzle metadata.', true);
      });
  }

  if (prevDayBtn) {
    prevDayBtn.addEventListener('click', function () {
      if (!state.date || (state.minDate && state.date <= state.minDate)) return;
      loadDifficulty(state.difficulty, shiftIsoDate(state.date, -1));
    });
  }

  if (nextDayBtn) {
    nextDayBtn.addEventListener('click', function () {
      if (!state.date || (state.maxDate && state.date >= state.maxDate)) return;
      var next = shiftIsoDate(state.date, 1);
      loadDifficulty(state.difficulty, next === state.maxDate ? '' : next);
    });
  }

  if (todayBtn) {
    todayBtn.addEventListener('click', function () {
      if (window.history && window.history.replaceState) {
        window.history.replaceState({}, '', window.location.pathname);
      }
      loadDifficulty(state.difficulty, '');
    });
  }

  if (datePickerEl) {
    datePickerEl.addEventListener('change', function () {
      var picked = (datePickerEl.value || '').trim();
      if (!picked) return;
      loadDifficulty(state.difficulty, picked === state.maxDate ? '' : picked);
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

  if (sortBtn) {
    sortBtn.addEventListener('click', function () {
      state.revealSort = state.revealSort === 'value' ? 'alpha' : 'value';
      renderAlphabetGrid();
    });
  }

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
      setFeedback('Enter a full 5-letter word.', true);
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
        if (sharePreviewEl && window.getSelection) {
          var range = document.createRange();
          range.selectNodeContents(sharePreviewEl);
          var sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
        }
        setFeedback('Share card selected below — press Ctrl+C / Cmd+C to copy!', false);
      });
  });

  var params = new URLSearchParams(window.location.search || '');
  var initialDiff = (params.get('difficulty') || 'normal').toLowerCase();
  if (['easy', 'normal', 'hard'].indexOf(initialDiff) === -1) {
    initialDiff = 'normal';
  }
  var initialDate = (params.get('date') || '').trim();
  loadDifficulty(initialDiff, initialDate);
})();
