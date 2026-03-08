/**
 * app.js — FriendShare Shared Utilities
 * Shared between index.html and dashboard.html
 */

'use strict';

// ─── Theme Toggle ─────────────────────────────────────────────────────────────

function initThemeToggle() {
  const savedTheme = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', savedTheme);
  updateThemeIcons();
}

function toggleTheme() {
  const currentTheme = document.documentElement.getAttribute('data-theme');
  const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', newTheme);
  localStorage.setItem('theme', newTheme);
  updateThemeIcons();
}

function updateThemeIcons() {
  const theme = document.documentElement.getAttribute('data-theme');
  document.querySelectorAll('.theme-toggle').forEach(btn => {
    const icon = btn.querySelector('.theme-toggle-icon');
    const text = btn.querySelector('.theme-toggle-text');
    if (icon) icon.textContent = theme === 'dark' ? '☀️' : '🌙';
    if (text) text.textContent = theme === 'dark' ? 'Light' : 'Dark';
  });
}

// ─── API Helpers ──────────────────────────────────────────────────────────────

const API = {
  async post(url, body) {
    // TODO: Add API fetch request to friend's server here — replace base URL
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    return res.json();
  },

  async get(url) {
    // TODO: Add API fetch request to friend's server here — replace base URL
    const res = await fetch(url);
    return res.json();
  },

  async uploadFile(url, formData) {
    const res = await fetch(url, { method: 'POST', body: formData });
    return res;
  }
};

// ─── Modal Helpers ────────────────────────────────────────────────────────────

function openModal(id) {
  const el = document.getElementById(id);
  if (el) { el.classList.add('active'); document.body.style.overflow = 'hidden'; }
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) { el.classList.remove('active'); document.body.style.overflow = ''; }
}

function closeAllModals() {
  document.querySelectorAll('.modal-overlay').forEach(m => m.classList.remove('active'));
  document.body.style.overflow = '';
}

// Close modal on overlay click
document.addEventListener('click', (e) => {
  if (e.target.classList.contains('modal-overlay')) {
    e.target.classList.remove('active');
    document.body.style.overflow = '';
  }
});

// Close modal on Escape
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeAllModals();
});

// ─── Message Helpers ──────────────────────────────────────────────────────────

function setMsg(elId, msg, type = '') {
  const el = document.getElementById(elId);
  if (!el) return;
  el.textContent = msg;
  el.className = 'form-msg ' + type;
}

function clearMsg(elId) {
  const el = document.getElementById(elId);
  if (el) { el.textContent = ''; el.className = 'form-msg'; }
}

// ─── Toast System ─────────────────────────────────────────────────────────────

function showToast(message, type = 'info', duration = 3500) {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const icons = { success: '✅', error: '❌', info: 'ℹ️', warning: '⚠️' };
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `
    <span class="toast-icon">${icons[type] || 'ℹ️'}</span>
    <span class="toast-msg">${message}</span>
  `;
  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add('fadeout');
    setTimeout(() => toast.remove(), 320);
  }, duration);
}

// ─── OTP Input Logic ──────────────────────────────────────────────────────────

function initOtpInputs(selector = '.otp-input') {
  const inputs = document.querySelectorAll(selector);
  inputs.forEach((input, i) => {
    input.addEventListener('input', (e) => {
      const val = e.target.value.replace(/\D/g, '');
      e.target.value = val.slice(-1);
      if (val && i < inputs.length - 1) inputs[i + 1].focus();
      updateOtpFilled(inputs);
    });
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Backspace' && !e.target.value && i > 0) {
        inputs[i - 1].focus();
        inputs[i - 1].value = '';
        updateOtpFilled(inputs);
      }
      if (e.key === 'ArrowLeft' && i > 0) inputs[i - 1].focus();
      if (e.key === 'ArrowRight' && i < inputs.length - 1) inputs[i + 1].focus();
    });
    input.addEventListener('paste', (e) => {
      e.preventDefault();
      const paste = (e.clipboardData || window.clipboardData).getData('text').replace(/\D/g, '');
      paste.split('').slice(0, inputs.length).forEach((char, j) => {
        if (inputs[j]) inputs[j].value = char;
      });
      updateOtpFilled(inputs);
      const next = Math.min(paste.length, inputs.length - 1);
      inputs[next].focus();
    });
  });
}

function updateOtpFilled(inputs) {
  inputs.forEach(inp => {
    inp.classList.toggle('filled', inp.value.length > 0);
  });
}

function getOtpValue(selector = '.otp-input') {
  return Array.from(document.querySelectorAll(selector))
    .map(i => i.value).join('');
}

function clearOtpInputs(selector = '.otp-input') {
  document.querySelectorAll(selector).forEach(i => {
    i.value = ''; i.classList.remove('filled');
  });
  const first = document.querySelector(selector);
  if (first) first.focus();
}

// ─── Button Loading State ─────────────────────────────────────────────────────

function setButtonLoading(btnId, loading, originalText) {
  const btn = document.getElementById(btnId);
  if (!btn) return;
  if (loading) {
    btn.dataset.original = originalText || btn.textContent;
    btn.textContent = 'Loading…';
    btn.disabled = true;
  } else {
    btn.textContent = btn.dataset.original || originalText || btn.textContent;
    btn.disabled = false;
  }
}
