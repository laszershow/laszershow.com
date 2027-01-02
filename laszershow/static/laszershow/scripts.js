var TxtRotate = function(el, toRotate, period) {
  this.toRotate = toRotate;
  this.el = el;
  this.loopNum = 0;
  this.period = parseInt(period, 10) || 2000;
  this.txt = '';
  this.isDeleting = false;
  this.tick();
};

TxtRotate.prototype.tick = function() {
  var i = this.loopNum % this.toRotate.length;
  var fullTxt = this.toRotate[i];

  if (this.isDeleting) {
    this.txt = fullTxt.substring(0, this.txt.length - 1);
  } else {
    this.txt = fullTxt.substring(0, this.txt.length + 1);
  }

  this.el.innerHTML = '<span class="wrap">' + this.txt + '</span>';

  var that = this;
  var delta = 300 - Math.random() * 100;

  if (this.isDeleting) {
    delta /= 2;
  }

  if (!this.isDeleting && this.txt === fullTxt) {
    delta = this.period;
    this.isDeleting = true;
  } else if (this.isDeleting && this.txt === '') {
    this.isDeleting = false;
    this.loopNum++;
    delta = 500;
  }

  setTimeout(function() {
    that.tick();
  }, delta);
};

window.addEventListener('load', function() {
  var reduced = document.documentElement.dataset.reducedMotion === 'true';
  var elements = document.getElementsByClassName('txt-rotate');
  for (var i = 0; i < elements.length; i++) {
    var toRotate = elements[i].getAttribute('data-rotate');
    var period = elements[i].getAttribute('data-period');
    if (toRotate) {
      var phrases = JSON.parse(toRotate);
      if (reduced && phrases.length) {
        elements[i].textContent = phrases[0];
      } else {
        new TxtRotate(elements[i], phrases, period);
      }
    }
  }
});

document.addEventListener('DOMContentLoaded', function() {
  var toggleBtn = document.querySelector('.navbar-toggler');
  var menu = document.getElementById('navbarSupportedContent');
  var togglerSvg = toggleBtn ? toggleBtn.querySelector('.toggler') : null;

  if (!toggleBtn || !menu) {
    return;
  }

  function setOpen(isOpen) {
    menu.classList.toggle('is-open', isOpen);
    toggleBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    if (togglerSvg) {
      togglerSvg.classList.toggle('open', isOpen);
    }
  }

  toggleBtn.addEventListener('click', function() {
    setOpen(!menu.classList.contains('is-open'));
  });

  document.addEventListener('keydown', function(evt) {
    if (evt.key === 'Escape' && menu.classList.contains('is-open')) {
      setOpen(false);
      toggleBtn.focus();
    }
  });
});

/* Persistent High-Contrast & Reduced-Motion accessibility toggles (#63) */
(function() {
  var CONTRAST_KEY = 'laszershow_high_contrast';
  var MOTION_KEY = 'laszershow_reduced_motion';

  function readBool(key, fallback) {
    try {
      var raw = window.localStorage.getItem(key);
      if (raw === 'true') return true;
      if (raw === 'false') return false;
    } catch (e) {
      // ignore storage errors
    }
    return fallback;
  }

  function writeBool(key, val) {
    try {
      window.localStorage.setItem(key, val ? 'true' : 'false');
    } catch (e) {
      // ignore storage errors
    }
  }

  var osReducedMotion = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var highContrast = readBool(CONTRAST_KEY, false);
  var reducedMotion = readBool(MOTION_KEY, osReducedMotion);

  function applyPrefs() {
    document.documentElement.dataset.highContrast = highContrast ? 'true' : 'false';
    document.documentElement.dataset.reducedMotion = reducedMotion ? 'true' : 'false';

    var cBtn = document.getElementById('a11y-contrast-toggle');
    if (cBtn) {
      cBtn.setAttribute('aria-pressed', highContrast ? 'true' : 'false');
      cBtn.textContent = 'high contrast: ' + (highContrast ? 'on' : 'off');
      cBtn.classList.toggle('is-active', highContrast);
    }

    var mBtn = document.getElementById('a11y-motion-toggle');
    if (mBtn) {
      mBtn.setAttribute('aria-pressed', reducedMotion ? 'true' : 'false');
      mBtn.textContent = 'reduced motion: ' + (reducedMotion ? 'on' : 'off');
      mBtn.classList.toggle('is-active', reducedMotion);
    }
  }

  applyPrefs();

  document.addEventListener('DOMContentLoaded', function() {
    applyPrefs();

    var cBtn = document.getElementById('a11y-contrast-toggle');
    if (cBtn) {
      cBtn.addEventListener('click', function() {
        highContrast = !highContrast;
        writeBool(CONTRAST_KEY, highContrast);
        applyPrefs();
      });
    }

    var mBtn = document.getElementById('a11y-motion-toggle');
    if (mBtn) {
      mBtn.addEventListener('click', function() {
        reducedMotion = !reducedMotion;
        writeBool(MOTION_KEY, reducedMotion);
        applyPrefs();
      });
    }
  });
})();
