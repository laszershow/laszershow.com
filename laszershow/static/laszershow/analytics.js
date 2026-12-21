(function () {
  'use strict';

  var ENDPOINT = '/analytics/event/';

  function sendEvent(eventType, target) {
    if (!eventType || !target) {
      return;
    }

    var body = JSON.stringify({
      event_type: String(eventType).toLowerCase(),
      target: String(target).toLowerCase()
    });

    try {
      if (navigator.sendBeacon) {
        var blob = new Blob([body], { type: 'application/json' });
        if (navigator.sendBeacon(ENDPOINT, blob)) {
          return;
        }
      }
      if (window.fetch) {
        window.fetch(ENDPOINT, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: body,
          keepalive: true,
          credentials: 'same-origin'
        }).catch(function () {});
      }
    } catch (e) {
      // Analytics must never interrupt site interactions
    }
  }

  window.laszerTrack = sendEvent;

  // Track outbound link hostnames only (no URL paths, query strings, or user info)
  document.addEventListener('click', function (evt) {
    var link = evt.target && evt.target.closest ? evt.target.closest('a[href]') : null;
    if (!link) {
      return;
    }
    var href = link.getAttribute('href') || '';
    if (!/^https?:\/\//i.test(href)) {
      return;
    }
    try {
      var parsed = new URL(href);
      if (parsed.hostname && parsed.hostname !== window.location.hostname) {
        sendEvent('outbound_click', parsed.hostname);
      }
    } catch (e) {
      // Ignore malformed URLs
    }
  });
})();
