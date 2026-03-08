/**
 * index.js — Landing Page & Auth Logic
 */

'use strict';

// ─── State ────────────────────────────────────────────────────────────────────

let currentEmail = '';
let currentMode = 'login'; // 'login' | 'register'

// ─── Init ─────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
  initThemeToggle();
  initOtpInputs('.otp-input:not(.reg-otp)');
  initOtpInputs('.reg-otp');
  bindAuthModal();
  bindNavButtons();
});

// ─── Navigation Buttons ───────────────────────────────────────────────────────

function bindNavButtons() {
  document.getElementById('navLoginBtn')?.addEventListener('click', () => {
    switchTab('login');
    openModal('authModal');
  });
  document.getElementById('heroLoginBtn')?.addEventListener('click', () => {
    switchTab('login');
    openModal('authModal');
  });
  document.getElementById('heroRegisterBtn')?.addEventListener('click', () => {
    switchTab('register');
    openModal('authModal');
  });
  document.getElementById('authClose')?.addEventListener('click', () => closeModal('authModal'));
}

// ─── Tab Switching ────────────────────────────────────────────────────────────

function switchTab(tab) {
  currentMode = tab;
  document.querySelectorAll('.auth-tab').forEach(t => {
    t.classList.toggle('active', t.dataset.tab === tab);
  });
  document.querySelectorAll('.auth-panel').forEach(p => {
    p.classList.toggle('active', p.id === `panel-${tab}`);
  });
  clearMsg('loginMsg'); clearMsg('otpMsg');
  clearMsg('regMsg'); clearMsg('regOtpMsg');
}

document.querySelectorAll('.auth-tab').forEach(tab => {
  tab.addEventListener('click', () => switchTab(tab.dataset.tab));
});

// ─── LOGIN FLOW ───────────────────────────────────────────────────────────────

/**
 * Step 1: Send OTP to email
 */
async function handleSendOtp() {
  const email = document.getElementById('loginEmail')?.value?.trim().toLowerCase();
  if (!email || !isValidEmail(email)) {
    return setMsg('loginMsg', 'Please enter a valid email address.', 'error');
  }
  clearMsg('loginMsg');
  setButtonLoading('sendOtpBtn', true);

  try {
    const res = await API.post('/api/send-otp', { email, mode: 'login' });
    if (res.success) {
      currentEmail = email;
      document.getElementById('otpEmailDisplay').textContent = email;
      goToStep('login', 2);
      clearOtpInputs('.otp-input:not(.reg-otp)');
    } else {
      setMsg('loginMsg', res.message || 'Failed to send OTP.', 'error');
    }
  } catch (e) {
    console.error('OTP error:', e);
    setMsg('loginMsg', 'Network error: ' + e.message + '. Please try again.', 'error');
  } finally {
    setButtonLoading('sendOtpBtn', false, 'Send OTP →');
  }
}

/**
 * Step 2: Verify OTP and log in
 */
async function verifyOTP() {
  const otp = getOtpValue('.otp-input:not(.reg-otp)');
  if (otp.length < 4) {
    return setMsg('otpMsg', 'Please enter the 4-digit OTP.', 'error');
  }
  clearMsg('otpMsg');
  setButtonLoading('verifyOtpBtn', true);

  try {
    const res = await API.post('/api/verify-otp', { email: currentEmail, otp, mode: 'login' });
    if (res.success) {
      setMsg('otpMsg', '✓ Verified! Redirecting…', 'success');
      setTimeout(() => { window.location.href = res.redirect || '/dashboard'; }, 600);
    } else {
      setMsg('otpMsg', res.message || 'Invalid OTP.', 'error');
      clearOtpInputs('.otp-input:not(.reg-otp)');
    }
  } catch (e) {
    setMsg('otpMsg', 'Network error. Please try again.', 'error');
  } finally {
    setButtonLoading('verifyOtpBtn', false, 'Verify & Sign In →');
  }
}

// ─── REGISTER FLOW ────────────────────────────────────────────────────────────

/**
 * Step 1 Register: Send OTP
 */
async function handleRegSendOtp() {
  const name = document.getElementById('regName')?.value?.trim();
  const email = document.getElementById('regEmail')?.value?.trim().toLowerCase();

  if (!name || name.length < 2) return setMsg('regMsg', 'Please enter your full name.', 'error');
  if (!email || !isValidEmail(email)) return setMsg('regMsg', 'Please enter a valid email.', 'error');

  clearMsg('regMsg');
  setButtonLoading('regSendOtpBtn', true);

  try {
    const res = await API.post('/api/send-otp', { email, mode: 'register' });
    if (res.success) {
      currentEmail = email;
      document.getElementById('regOtpEmailDisplay').textContent = email;
      goToStep('reg', 2);
      clearOtpInputs('.reg-otp');
    } else {
      setMsg('regMsg', res.message || 'Failed to send OTP.', 'error');
    }
  } catch (e) {
    setMsg('regMsg', 'Network error. Please try again.', 'error');
  } finally {
    setButtonLoading('regSendOtpBtn', false, 'Send Verification OTP →');
  }
}

/**
 * Step 2 Register: Verify and create account
 */
async function verifyRegOTP() {
  const otp = getOtpValue('.reg-otp');
  const name = document.getElementById('regName')?.value?.trim();

  if (otp.length < 4) return setMsg('regOtpMsg', 'Please enter the 4-digit OTP.', 'error');
  clearMsg('regOtpMsg');
  setButtonLoading('verifyRegOtpBtn', true);

  try {
    const res = await API.post('/api/verify-otp', { email: currentEmail, otp, name, mode: 'register' });
    if (res.success) {
      setMsg('regOtpMsg', '✓ Account created! Redirecting…', 'success');
      setTimeout(() => { window.location.href = res.redirect || '/dashboard'; }, 600);
    } else {
      setMsg('regOtpMsg', res.message || 'Invalid OTP.', 'error');
      clearOtpInputs('.reg-otp');
    }
  } catch (e) {
    setMsg('regOtpMsg', 'Network error.', 'error');
  } finally {
    setButtonLoading('verifyRegOtpBtn', false, 'Create Account →');
  }
}

// ─── Step Navigation ──────────────────────────────────────────────────────────

function goToStep(panel, step) {
  const prefix = panel === 'login' ? 'login' : 'reg';
  document.querySelectorAll(`#panel-${panel === 'login' ? 'login' : 'register'} .auth-step`)
    .forEach(s => s.classList.remove('active'));
  const target = document.getElementById(`${prefix}-step${step}`);
  if (target) target.classList.add('active');
}

// ─── Event Bindings ───────────────────────────────────────────────────────────

function bindAuthModal() {
  document.getElementById('sendOtpBtn')?.addEventListener('click', handleSendOtp);
  document.getElementById('verifyOtpBtn')?.addEventListener('click', verifyOTP);
  document.getElementById('regSendOtpBtn')?.addEventListener('click', handleRegSendOtp);
  document.getElementById('verifyRegOtpBtn')?.addEventListener('click', verifyRegOTP);

  document.getElementById('backToEmail')?.addEventListener('click', () => {
    goToStep('login', 1);
    clearOtpInputs('.otp-input:not(.reg-otp)');
    clearMsg('otpMsg');
  });

  // Enter key support
  document.getElementById('loginEmail')?.addEventListener('keydown', e => {
    if (e.key === 'Enter') handleSendOtp();
  });
}

// ─── Utility ──────────────────────────────────────────────────────────────────

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}
