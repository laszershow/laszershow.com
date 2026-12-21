(function () {
  var loadMoreBtn = document.getElementById('feed-load-more');
  var feedList = document.getElementById('feed-list');
  var feedStatus = document.getElementById('feed-status');

  if (!loadMoreBtn || !feedList || !window.fetch) {
    return;
  }

  var isLoading = false;

  loadMoreBtn.addEventListener('click', function (event) {
    var apiUrl = loadMoreBtn.getAttribute('data-feed-api');
    if (!apiUrl) {
      return;
    }

    event.preventDefault();
    if (isLoading) {
      return;
    }

    isLoading = true;
    var previousLabel = loadMoreBtn.textContent;
    loadMoreBtn.textContent = 'loading...';
    loadMoreBtn.setAttribute('aria-busy', 'true');
    loadMoreBtn.classList.add('is-loading');
    if (typeof window.laszerTrack === 'function') {
      window.laszerTrack('feed_load_more', 'home');
    }

    fetch(apiUrl, {
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
        Accept: 'application/json'
      }
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error('Failed to load feed page');
        }
        return response.json();
      })
      .then(function (data) {
        if (data.html) {
          var temp = document.createElement('div');
          temp.innerHTML = data.html;
          while (temp.firstChild) {
            feedList.appendChild(temp.firstChild);
          }
        }

        if (feedStatus && typeof data.total_count === 'number') {
          var unit = data.total_count === 1 ? 'update' : 'updates';
          var loadedCount = feedList.querySelectorAll('.feed-item').length;
          var shown = Math.min(loadedCount, data.total_count);
          feedStatus.textContent = 'showing ' + shown + ' of ' + data.total_count + ' ' + unit;
        }

        if (data.has_next && data.next_api_url) {
          loadMoreBtn.setAttribute('data-feed-api', data.next_api_url);
          if (data.next_page_url) {
            loadMoreBtn.setAttribute('href', data.next_page_url);
          }
          var remaining = data.remaining_count || 0;
          loadMoreBtn.textContent = remaining > 0 ? 'load more (' + remaining + ' more)' : 'load more';
          loadMoreBtn.removeAttribute('aria-busy');
          loadMoreBtn.classList.remove('is-loading');
        } else {
          loadMoreBtn.remove();
        }
      })
      .catch(function () {
        // Fall back to standard pagination link if the async request fails
        loadMoreBtn.textContent = previousLabel;
        loadMoreBtn.removeAttribute('aria-busy');
        loadMoreBtn.classList.remove('is-loading');
        window.location.href = loadMoreBtn.getAttribute('href');
      })
      .finally(function () {
        isLoading = false;
      });
  });
})();
