/**
 * Client-side controller for /metrics/ and /metrics/qa/ (laszer//pulse).
 *
 * Responsibilities:
 * - Applies CSP-safe bar/progress percentages from `data-pct` attributes.
 * - Snaps the 14-day traffic chart scroll position to the latest (rightmost) day.
 * - Handles manual refresh polling against `/analytics/summary/`.
 */
(function () {
	function applyBarSizes() {
		document.querySelectorAll('.metrics-bar-fill[data-pct]').forEach(function (el) {
			var pct = Math.max(0, Math.min(100, Number(el.getAttribute('data-pct')) || 0));
			el.style.height = pct + '%';
		});
		document.querySelectorAll('.metrics-progress-fill[data-pct]').forEach(function (el) {
			var pct = Math.max(0, Math.min(100, Number(el.getAttribute('data-pct')) || 0));
			el.style.width = pct + '%';
		});
	}

	function setText(id, value) {
		var el = document.getElementById(id);
		if (el && value !== undefined && value !== null) {
			el.textContent = String(value);
		}
	}

	function renderDailyChart(rows) {
		var container = document.getElementById('metrics-daily-chart');
		if (!container || !Array.isArray(rows)) {
			return;
		}
		var maxViews = rows.reduce(function (m, r) {
			return Math.max(m, Number(r.views) || 0);
		}, 0);
		container.innerHTML = '';
		rows.forEach(function (row) {
			var views = Number(row.views) || 0;
			var pct = maxViews > 0 ? Math.round((views / maxViews) * 100) : 0;

			var col = document.createElement('div');
			col.className = 'metrics-bar-col';
			col.title = row.label + ': ' + views + ' visits';

			var count = document.createElement('span');
			count.className = 'metrics-bar-count';
			count.textContent = String(views);

			var track = document.createElement('div');
			track.className = 'metrics-bar-track';

			var fill = document.createElement('div');
			fill.className = 'metrics-bar-fill';
			fill.setAttribute('data-pct', String(pct));
			track.appendChild(fill);

			var label = document.createElement('span');
			label.className = 'metrics-bar-label';
			label.textContent = row.label;

			col.appendChild(count);
			col.appendChild(track);
			col.appendChild(label);
			container.appendChild(col);
		});
	}

	function renderGamesList(rows) {
		var container = document.getElementById('metrics-games-list');
		if (!container || !Array.isArray(rows)) {
			return;
		}
		var maxStarts = rows.reduce(function (m, r) {
			return Math.max(m, Number(r.starts) || 0);
		}, 0);
		container.innerHTML = '';
		rows.forEach(function (row) {
			var starts = Number(row.starts) || 0;
			var completions = Number(row.completions) || 0;
			var rate = Number(row.completion_rate) || 0;
			var pct = maxStarts > 0 ? Math.round((starts / maxStarts) * 100) : 0;

			var item = document.createElement('div');
			item.className = 'metrics-game-row';

			var head = document.createElement('div');
			head.className = 'metrics-game-head';

			var name = document.createElement('span');
			name.className = 'metrics-game-name';
			name.textContent = row.label;

			var nums = document.createElement('span');
			nums.className = 'metrics-game-nums';
			nums.textContent = starts + ' runs \u00b7 ' + completions + ' completed (' + rate + '%)';

			head.appendChild(name);
			head.appendChild(nums);

			var track = document.createElement('div');
			track.className = 'metrics-progress-track';
			track.setAttribute('aria-hidden', 'true');

			var fill = document.createElement('div');
			fill.className = 'metrics-progress-fill';
			fill.setAttribute('data-pct', String(pct));
			track.appendChild(fill);

			item.appendChild(head);
			item.appendChild(track);
			container.appendChild(item);
		});
	}

	function renderTopPages(rows) {
		var container = document.getElementById('metrics-top-pages');
		if (!container || !Array.isArray(rows)) {
			return;
		}
		container.innerHTML = '';
		rows.forEach(function (item) {
			var li = document.createElement('li');
			var code = document.createElement('code');
			code.textContent = item.path;
			var span = document.createElement('span');
			span.textContent = String(item.views);
			li.appendChild(code);
			li.appendChild(span);
			container.appendChild(li);
		});
	}

	function snapDailyChartToLatest() {
		var container = document.getElementById('metrics-daily-chart');
		if (container) {
			container.scrollLeft = container.scrollWidth;
		}
	}

	applyBarSizes();
	snapDailyChartToLatest();

	var refreshBtn = document.getElementById('metrics-refresh-btn');
	if (!refreshBtn || !window.fetch) {
		return;
	}
	var summaryUrl = refreshBtn.getAttribute('data-summary-url');

	refreshBtn.addEventListener('click', function () {
		refreshBtn.disabled = true;
		refreshBtn.textContent = 'polling...';
		fetch(summaryUrl, { headers: { Accept: 'application/json' } })
			.then(function (resp) {
				if (!resp.ok) {
					throw new Error('Summary fetch failed');
				}
				return resp.json();
			})
			.then(function (data) {
				setText('metrics-dau', data.dau);
				setText('metrics-mau', data.mau);
				setText('metrics-yau', data.yau);
				setText('metrics-total-views', data.total_pageviews);
				setText('metrics-recent-views', data.recent_pageviews);
				setText('metrics-games-started', data.games_started);
				setText('metrics-games-completed', data.games_completed);
				setText('metrics-feed-loads', data.feed_load_more);
				renderDailyChart(data.daily_pageviews);
				renderGamesList(data.games_breakdown);
				renderTopPages(data.top_pages);
				applyBarSizes();
				snapDailyChartToLatest();
			})
			.catch(function () {
				// Keep existing counters visible on transient errors.
			})
			.finally(function () {
				refreshBtn.disabled = false;
				refreshBtn.textContent = 'refresh';
			});
	});
})();
