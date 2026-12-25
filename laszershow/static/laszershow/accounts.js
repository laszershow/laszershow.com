(function () {
	'use strict';

	var callsign = '';
	try {
		callsign = (window.localStorage.getItem('laszercade_callsign') || '').trim();
	} catch (e) {
		return;
	}
	if (!callsign) {
		return;
	}

	var signupInput = document.getElementById('id_guest_callsign');
	var signupWrap = document.getElementById('signup-callsign-wrap');
	var signupLabel = document.getElementById('signup-callsign-label');
	if (signupInput && signupWrap && signupLabel) {
		signupInput.value = callsign;
		signupLabel.textContent = callsign;
		signupWrap.classList.remove('is-hidden');
	}

	var claimInput = document.getElementById('id_callsign');
	var claimHint = document.getElementById('settings-callsign-hint');
	if (claimInput && !claimInput.value) {
		claimInput.value = callsign;
		if (claimHint) {
			claimHint.textContent = 'Detected your browser guest callsign: ' + callsign;
			claimHint.classList.remove('is-hidden');
		}
	}
})();
