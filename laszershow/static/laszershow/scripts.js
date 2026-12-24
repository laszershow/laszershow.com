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
  var elements = document.getElementsByClassName('txt-rotate');
  for (var i = 0; i < elements.length; i++) {
    var toRotate = elements[i].getAttribute('data-rotate');
    var period = elements[i].getAttribute('data-period');
    if (toRotate) {
      new TxtRotate(elements[i], JSON.parse(toRotate), period);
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
