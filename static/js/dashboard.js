/**
 * dashboard.js — FriendShare Dashboard Logic
 */

'use strict';

// ─── State ────────────────────────────────────────────────────────────────────

let currentUser = null;
let currentCircles = [];
let supportedFormats = {};
let selectedFile = null;
let currentCircleId = null;

// Upload state
let uploadSelectedFile = null;
let uploadCircleType = 'vault';
let uploadClassifyMode = 'auto';
let uploadLockerId = null;

// Locker state
let currentLockerId = null;
let currentLocker = null;

// ─── Init ─────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', async () => {
  initThemeToggle();
  await loadUser();
  await loadCircles();
  bindTopbar();
  bindSidebar();
  bindModals();
  bindConverter();
  bindUserDropdown();
  bindUpload();
  loadHighlights();
});

// ─── User ─────────────────────────────────────────────────────────────────────

/**
 * Load current user data
 * TODO: Add API fetch request to friend's server here
 */
async function loadUser() {
  try {
    const res = await API.get('/api/user');
    if (!res.success) {
      window.location.href = '/';
      return;
    }
    currentUser = res.user;
    document.getElementById('userName').textContent = currentUser.name;
    document.getElementById('userAvatar').textContent = currentUser.avatar || currentUser.name?.slice(0,2).toUpperCase();
    document.getElementById('friendsBadge').textContent = currentUser.friends?.length || 0;

    // Profile section
    document.getElementById('profileAvatarLg').textContent = currentUser.avatar;
    document.getElementById('profileName').textContent = currentUser.name;
    document.getElementById('profileEmail').textContent = currentUser.email;
    document.getElementById('statsCircles').textContent = currentUser.circles?.length || 0;
    document.getElementById('statsFriends').textContent = currentUser.friends?.length || 0;
  } catch (e) {
    console.error('Failed to load user', e);
    window.location.href = '/';
  }
}

// ─── Circles ─────────────────────────────────────────────────────────────────

/**
 * Load and render user's circles
 * TODO: Add API fetch request to friend's server here
 */
async function loadCircles() {
  try {
    const res = await API.get('/api/circles');
    if (res.success) {
      currentCircles = res.circles;
      renderCircles(currentCircles);
    }
  } catch (e) {
    console.error('Failed to load circles', e);
  }
}

function renderCircles(circles) {
  const grid = document.getElementById('circlesGrid');
  if (!grid) return;

  if (!circles.length) {
    grid.innerHTML = `
      <div class="empty-state">
        <span>🌐</span>
        <p>No circles yet — create one or join with an invite code!</p>
      </div>`;
    return;
  }

  const subjectIcons = { 'Physics': '⚛️', 'Chemistry': '🧪', 'Mathematics': '📐', 'Maths': '📐', 'Biology': '🧬', 'English': '📝', 'History': '🏛️', 'Computer': '💻' };

  grid.innerHTML = circles.map(c => `
    <div class="circle-card" data-id="${c.id}" style="--card-accent: ${c.color}" onclick="openCircleDetail('${c.id}')">
      <div class="circle-card-header">
        <span class="circle-type-badge ${c.type === 'btw' ? 'badge-btw' : 'badge-vault'}">
          ${c.type === 'btw' ? '📚 BTW Room' : '🔒 Vault'}
        </span>
        <div class="circle-card-icon" style="background: ${c.color}22">
          <span>${c.type === 'btw' ? '📖' : '⬡'}</span>
        </div>
      </div>
      <div class="circle-card-name">${escHtml(c.name)}</div>
      <div class="circle-card-desc">${escHtml(c.description || '')}</div>
      <div class="circle-card-footer">
        <div class="circle-meta">
          <div class="circle-meta-item">
            <span class="meta-val">${c.members}</span>
            <span class="meta-label">Members</span>
          </div>
          <div class="circle-meta-item">
            <span class="meta-val">${c.files}</span>
            <span class="meta-label">Files</span>
          </div>
        </div>
        <span class="circle-invite">${c.invite_code}</span>
      </div>
    </div>
  `).join('');
}

/**
 * Open a circle's detail view
 * TODO: Add API fetch request to friend's server here
 */
async function openCircleDetail(circleId) {
  try {
    const res = await API.get(`/api/circles/${circleId}`);
    if (!res.success) return;

    const circle = res.circle;
    currentCircleId = circleId;

    // Update circle in currentCircles array
    const circleIndex = currentCircles.findIndex(c => c.id === circleId);
    if (circleIndex !== -1) {
      currentCircles[circleIndex] = { ...currentCircles[circleIndex], ...circle };
    }

    document.getElementById('circleDetailName').textContent = circle.name;
    document.getElementById('circleDetailDesc').textContent = circle.description || '';
    document.getElementById('circleDetailType').textContent = circle.type === 'btw' ? '📚 BTW Room' : '🔒 Vault';

    const codeEl = document.getElementById('circleDetailCode');
    codeEl.textContent = `🔑 ${circle.invite_code}`;
    codeEl.onclick = () => {
      navigator.clipboard.writeText(circle.invite_code).then(() => showToast('Invite code copied!', 'success'));
    };

    const vaultView = document.getElementById('vaultView');
    const btwView = document.getElementById('btwView');

    // Clear both locker sections first
    document.getElementById('vaultLockers').innerHTML = '';
    document.getElementById('btwLockers').innerHTML = '';

    // Render lockers in the correct section based on circle type
    if (circle.lockers && circle.lockers.length) {
      renderLockers(circle.lockers, circle.type);
    }

    if (circle.type === 'btw') {
      vaultView.style.display = 'none';
      btwView.style.display = 'block';
      // Fetch BTW files
      await loadCircleFiles(circleId, 'btw');
    } else {
      vaultView.style.display = 'block';
      btwView.style.display = 'none';
      // Fetch vault files
      await loadCircleFiles(circleId, 'vault');
    }

    switchSection('circle-detail');
  } catch (e) {
    showToast('Failed to load circle', 'error');
  }
}

/**
 * Load files for a circle from the server
 */
async function loadCircleFiles(circleId, type) {
  try {
    const res = await API.get(`/api/circle/${circleId}/files`);
    if (!res.success) return;

    const circleIndex = currentCircles.findIndex(c => c.id === circleId);
    if (circleIndex === -1) return;

    if (type === 'vault') {
      currentCircles[circleIndex].files = res.files || [];
      renderVault(currentCircles[circleIndex]);
    } else {
      currentCircles[circleIndex].subjects = res.subjects || {};
      renderBTWRoom(currentCircles[circleIndex]);
    }
  } catch (e) {
    console.error('Failed to load circle files', e);
  }
}

function renderVault(circle) {
  const container = document.getElementById('vaultFiles');
  let files = circle.files || [];

  // Sort files by uploaded_at descending (newest first)
  files = [...files].sort((a, b) => {
    const dateA = new Date(a.uploaded_at || a.uploaded || 0);
    const dateB = new Date(b.uploaded_at || b.uploaded || 0);
    return dateB - dateA;
  });

  if (!files.length) {
    container.innerHTML = `<div class="empty-state"><span>📭</span><p>No files yet in this vault</p></div>`;
    return;
  }

  container.innerHTML = files.map(f => `
    <div class="file-row" data-file-id="${f.id}">
      <span class="file-row-icon">${getFileIcon(f.ext)}</span>
      <div class="file-row-info">
        <div class="file-row-name">${escHtml(f.name)}</div>
        <div class="file-row-meta">${f.size_display || f.size} · Uploaded ${formatDate(f.uploaded_at || f.uploaded)} · by ${escHtml(f.uploaded_by)}</div>
      </div>
      <div class="file-actions">
        <button class="btn-file-action btn-view" onclick="viewFile('${f.id}')" title="View file">👁️</button>
        <button class="btn-file-action btn-download" onclick="downloadFile('${f.id}')" title="Download">⬇️</button>
        <button class="btn-delete-file" onclick="deleteFile('${f.id}')" title="Delete file">🗑️</button>
      </div>
    </div>
  `).join('');
}

function renderBTWRoom(circle) {
  const container = document.getElementById('btwSubjects');
  const subjects = circle.subjects || {};
  const subjectColors = {
    'Physics': '#4FACFE',
    'Chemistry': '#43E97B',
    'Mathematics': '#FA709A',
    'Maths': '#FA709A',
    'Biology': '#A18CD1',
    'English': '#FDB99B',
    'History': '#F093FB',
    'Computer': '#7c6fff',
    'Computer Science': '#7c6fff',
    'CS': '#7c6fff',
    'Physical Education': '#FF6B6B',
    'PE': '#FF6B6B',
    'General': '#9494b8'
  };
  const subjectIcons = {
    'Physics': '⚛️',
    'Chemistry': '🧪',
    'Mathematics': '📐',
    'Maths': '📐',
    'Biology': '🧬',
    'English': '📝',
    'History': '🏛️',
    'Computer': '💻',
    'Computer Science': '💻',
    'CS': '💻',
    'Physical Education': '🏃',
    'PE': '🏃',
    'General': '📁'
  };

  if (!Object.keys(subjects).length) {
    container.innerHTML = `<div class="empty-state"><span>📚</span><p>No subjects yet in this BTW room</p></div>`;
    return;
  }

  container.innerHTML = Object.entries(subjects).map(([subj, files], i) => {
    // Sort files by uploaded_at descending (newest first)
    const sortedFiles = [...files].sort((a, b) => {
      const dateA = new Date(a.uploaded_at || a.uploaded || 0);
      const dateB = new Date(b.uploaded_at || b.uploaded || 0);
      return dateB - dateA;
    });

    return `
    <div class="subject-folder">
      <div class="subject-header" onclick="toggleSubject(this)">
        <span class="subject-icon">${subjectIcons[subj] || '📁'}</span>
        <span class="subject-name" style="color: ${subjectColors[subj] || '#7c6fff'}">${escHtml(subj)}</span>
        <span class="subject-count">${sortedFiles.length} file${sortedFiles.length !== 1 ? 's' : ''}</span>
        <span class="subject-toggle">▶</span>
      </div>
      <div class="subject-files ${i === 0 ? 'open' : ''}">
        ${sortedFiles.map(f => `
          <div class="subject-file" data-file-id="${f.id}">
            <span class="sf-file-icon">${getFileIcon(f.ext)}</span>
            <span class="sf-file-name">${escHtml(f.name)}</span>
            <span class="sf-file-meta">${f.size_display || f.size} · ${formatDate(f.uploaded_at || f.uploaded)}</span>
            <div class="subject-file-actions">
              <button class="btn-file-action btn-view" onclick="viewFile('${f.id}')" title="View file">👁️</button>
              <button class="btn-file-action btn-download" onclick="downloadFile('${f.id}')" title="Download">⬇️</button>
              <button class="btn-delete-subject-file" onclick="deleteFile('${f.id}')" title="Delete file">🗑️</button>
            </div>
          </div>
        `).join('')}
      </div>
    </div>
  `;
  }).join('');

  // Open first subject header
  const firstHeader = container.querySelector('.subject-header');
  if (firstHeader) firstHeader.classList.add('open');
}

function toggleSubject(header) {
  header.classList.toggle('open');
  const files = header.nextElementSibling;
  files.classList.toggle('open');
}

// ─── Highlights ───────────────────────────────────────────────────────────────

/**
 * Load week highlights
 * TODO: Add API fetch request to friend's server here
 */
async function loadHighlights() {
  try {
    const res = await API.get('/api/highlights');
    const list = document.getElementById('highlightsList');
    if (!list) return;

    if (!res.success || !res.highlights?.length) {
      list.innerHTML = `<div class="empty-state"><span>📭</span><p>No highlights this week</p></div>`;
      return;
    }

    const medals = ['🥇', '🥈', '🥉'];
    list.innerHTML = res.highlights.map((h, i) => `
      <div class="highlight-item">
        <span class="hl-rank">${medals[i] || (i+1)}</span>
        <span class="hl-icon">📄</span>
        <div class="hl-info">
          <div class="hl-name">${escHtml(h.title)}</div>
          <div class="hl-meta">${escHtml(h.circle)} · ${h.size}</div>
        </div>
        <div class="hl-reads">
          <span class="reads-num">${h.reads}</span>
          <span class="reads-label">reads</span>
        </div>
      </div>
    `).join('');
  } catch (e) {
    console.error('Failed to load highlights', e);
  }
}

// ─── Friends ─────────────────────────────────────────────────────────────────

/**
 * Load friends list
 * TODO: Add API fetch request to friend's server here
 */
async function loadFriends() {
  try {
    const res = await API.get('/api/friends');
    const list = document.getElementById('friendsList');
    if (!list) return;

    if (!res.friends?.length) {
      list.innerHTML = `<div class="empty-state" style="padding: 30px 0;"><span>👋</span><p>No friends yet — add one above!</p></div>`;
      return;
    }

    list.innerHTML = res.friends.map(f => `
      <div class="friend-item">
        <div class="friend-avatar">${f.avatar || f.name?.slice(0,2).toUpperCase()}</div>
        <div class="friend-info">
          <div class="friend-name">${escHtml(f.name)}</div>
          <div class="friend-email">${escHtml(f.email)}</div>
        </div>
      </div>
    `).join('');
  } catch (e) {
    console.error(e);
  }
}

/**
 * Load pending friend requests
 */
async function loadFriendRequests() {
  try {
    const res = await API.get('/api/friends/requests');
    const section = document.getElementById('friendRequestsSection');
    const list = document.getElementById('friendRequestsList');
    const badge = document.getElementById('requestsBadge');
    
    if (!section || !list) return;

    if (!res.requests?.length) {
      section.style.display = 'none';
      return;
    }

    section.style.display = 'block';
    badge.textContent = res.requests.length;

    list.innerHTML = res.requests.map(r => `
      <div class="friend-request-item">
        <div class="friend-avatar">${r.sender_avatar || r.sender_name?.slice(0,2).toUpperCase()}</div>
        <div class="friend-request-info">
          <div class="friend-request-sender">${escHtml(r.sender_name)}</div>
          <div class="friend-request-email">${escHtml(r.sender_email)}</div>
        </div>
        <div class="friend-request-actions">
          <button class="btn-request-action btn-accept" onclick="acceptFriendRequest('${r.id}')">✓</button>
          <button class="btn-request-action btn-decline" onclick="declineFriendRequest('${r.id}')">✕</button>
        </div>
      </div>
    `).join('');
  } catch (e) {
    console.error('Failed to load friend requests', e);
  }
}

/**
 * Accept a friend request
 */
async function acceptFriendRequest(requestId) {
  try {
    const res = await API.post(`/api/friends/requests/${requestId}/accept`, {});
    if (res.success) {
      showToast(res.message || 'Friend request accepted!', 'success');
      await loadFriendRequests();
      await loadFriends();
    } else {
      showToast(res.message || 'Failed to accept request', 'error');
    }
  } catch (e) {
    showToast('Network error', 'error');
  }
}

/**
 * Decline a friend request
 */
async function declineFriendRequest(requestId) {
  try {
    const res = await API.post(`/api/friends/requests/${requestId}/decline`, {});
    if (res.success) {
      showToast('Friend request declined', 'success');
      await loadFriendRequests();
    } else {
      showToast('Failed to decline request', 'error');
    }
  } catch (e) {
    showToast('Network error', 'error');
  }
}

/**
 * Add a friend by email
 * TODO: Add API fetch request to friend's server here
 */
async function addFriend(email) {
  if (!email || !email.includes('@')) {
    return setMsg('friendMsg', 'Enter a valid email address.', 'error');
  }
  clearMsg('friendMsg');
  setButtonLoading('addFriendBtn', true);

  try {
    const res = await API.post('/api/friends/add', { email });
    if (res.success) {
      setMsg('friendMsg', res.message, 'success');
      document.getElementById('addFriendInput').value = '';
      document.getElementById('friendsBadge').textContent = (currentUser.friends?.length || 0) + 1;
      await loadFriends();
    } else {
      setMsg('friendMsg', res.message || 'Could not add friend.', 'error');
    }
  } catch (e) {
    setMsg('friendMsg', 'Network error.', 'error');
  } finally {
    setButtonLoading('addFriendBtn', false, 'Add');
  }
}

// ─── File Converter ───────────────────────────────────────────────────────────

function bindConverter() {
  loadSupportedFormats();

  const dropzone = document.getElementById('converterDropzone');
  const fileInput = document.getElementById('converterFileInput');
  const clearBtn = document.getElementById('clearFileBtn');
  const convertBtn = document.getElementById('convertBtn');
  const formatSelect = document.getElementById('targetFormatSelect');

  // Drag & drop
  dropzone?.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('drag-over'); });
  dropzone?.addEventListener('dragleave', () => dropzone.classList.remove('drag-over'));
  dropzone?.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) handleFileSelect(file);
  });

  fileInput?.addEventListener('change', (e) => {
    if (e.target.files[0]) handleFileSelect(e.target.files[0]);
  });

  clearBtn?.addEventListener('click', () => {
    selectedFile = null;
    fileInput.value = '';
    document.getElementById('converterSelected').style.display = 'none';
    document.getElementById('converterDropzone').style.display = 'flex';
    document.getElementById('converterControls').style.display = 'none';
    document.getElementById('converterProgress').style.display = 'none';
  });

  formatSelect?.addEventListener('change', () => {
    if (convertBtn) convertBtn.disabled = !formatSelect.value;
  });

  convertBtn?.addEventListener('click', runConversion);
}

/**
 * Load supported conversion formats from server
 * TODO: Add API fetch request to friend's server here
 */
async function loadSupportedFormats() {
  try {
    const res = await API.get('/api/convert/formats');
    if (res.success) supportedFormats = res.formats;
  } catch (e) {
    console.error('Could not load formats', e);
  }
}

function handleFileSelect(file) {
  selectedFile = file;
  const ext = file.name.split('.').pop().toLowerCase();
  const icons = { pdf: '📑', png: '🖼️', jpg: '🖼️', jpeg: '🖼️', gif: '🎞️', bmp: '🖼️', webp: '🖼️', txt: '📝', md: '✍️', csv: '📊', docx: '📋' };

  document.getElementById('selectedIcon').textContent = icons[ext] || '📄';
  document.getElementById('selectedName').textContent = file.name;
  document.getElementById('selectedSize').textContent = formatBytes(file.size);

  document.getElementById('converterDropzone').style.display = 'none';
  document.getElementById('converterSelected').style.display = 'block';
  document.getElementById('converterControls').style.display = 'flex';
  document.getElementById('converterProgress').style.display = 'none';

  // Populate format options
  const formats = supportedFormats[ext] || [];
  const select = document.getElementById('targetFormatSelect');
  select.innerHTML = '<option value="">Select target format…</option>' +
    formats.map(f => `<option value="${f}">.${f.toUpperCase()}</option>`).join('');
  
  if (document.getElementById('convertBtn')) {
    document.getElementById('convertBtn').disabled = true;
  }

  if (!formats.length) {
    select.innerHTML = '<option value="">No conversions available for .${ext}</option>';
  }
}

/**
 * Run the file conversion
 * Sends file to Flask server for real conversion
 */
async function runConversion() {
  if (!selectedFile) return;
  const target = document.getElementById('targetFormatSelect').value;
  if (!target) return showToast('Select a target format first.', 'warning');

  document.getElementById('converterProgress').style.display = 'flex';
  document.getElementById('converterControls').style.display = 'none';
  document.getElementById('progressLabel').textContent = `Converting to .${target.toUpperCase()}…`;
  
  // TODO: Add API fetch request to friend's server here — for prod deployment
  // The conversion runs on Flask /api/convert endpoint

  try {
    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('target_format', target);

    const res = await fetch('/api/convert', { method: 'POST', body: formData });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.message || 'Conversion failed');
    }

    const blob = await res.blob();
    const ext = selectedFile.name.split('.').pop().toLowerCase();
    const baseName = selectedFile.name.replace(/\.[^/.]+$/, '');
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = `${baseName}_converted.${target}`;
    document.body.appendChild(a); a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    showToast(`Converted to .${target.toUpperCase()} successfully!`, 'success');
    document.getElementById('progressLabel').textContent = '✓ Done! File downloaded.';
    document.getElementById('progressBar').style.width = '100%';
    document.getElementById('progressBar').style.animation = 'none';
    
    setTimeout(() => {
      document.getElementById('converterProgress').style.display = 'none';
      document.getElementById('converterControls').style.display = 'flex';
    }, 2000);

  } catch (e) {
    document.getElementById('converterProgress').style.display = 'none';
    document.getElementById('converterControls').style.display = 'flex';
    showToast(e.message || 'Conversion failed. Try a different format.', 'error');
  }
}

// ─── Create Circle ────────────────────────────────────────────────────────────

/**
 * Create a new circle
 * TODO: Add API fetch request to friend's server here
 */
async function createCircle() {
  const name = document.getElementById('newCircleName')?.value?.trim();
  const desc = document.getElementById('newCircleDesc')?.value?.trim();
  const type = document.querySelector('input[name="circleType"]:checked')?.value || 'vault';

  if (!name) return setMsg('createCircleMsg', 'Please enter a circle name.', 'error');
  clearMsg('createCircleMsg');
  setButtonLoading('createCircleSubmit', true);

  try {
    const res = await API.post('/api/circles/create', { name, description: desc, type });
    if (res.success) {
      closeModal('createCircleModal');
      document.getElementById('newCircleName').value = '';
      document.getElementById('newCircleDesc').value = '';
      showToast(`Circle "${name}" created!`, 'success');
      await loadCircles();
      if (currentUser) {
        document.getElementById('statsCircles').textContent = (parseInt(document.getElementById('statsCircles').textContent) || 0) + 1;
      }
    } else {
      setMsg('createCircleMsg', res.message || 'Failed to create circle.', 'error');
    }
  } catch (e) {
    setMsg('createCircleMsg', 'Network error.', 'error');
  } finally {
    setButtonLoading('createCircleSubmit', false, 'Create Circle');
  }
}

// ─── Join Circle ──────────────────────────────────────────────────────────────

/**
 * Join a circle by invite code
 * TODO: Add API fetch request to friend's server here
 */
async function joinCircle() {
  const code = document.getElementById('joinCodeInput')?.value?.trim().toUpperCase();
  if (!code) return setMsg('joinCircleMsg', 'Enter an invite code.', 'error');
  clearMsg('joinCircleMsg');
  setButtonLoading('joinCircleSubmit', true);

  try {
    const res = await API.post('/api/circles/join', { code });
    if (res.success) {
      closeModal('joinCircleModal');
      document.getElementById('joinCodeInput').value = '';
      showToast(res.message || 'Joined circle!', 'success');
      await loadCircles();
    } else {
      setMsg('joinCircleMsg', res.message || 'Invalid code.', 'error');
    }
  } catch (e) {
    setMsg('joinCircleMsg', 'Network error.', 'error');
  } finally {
    setButtonLoading('joinCircleSubmit', false, 'Join Circle');
  }
}

/**
 * Leave a circle (only non-creators can leave)
 */
async function leaveCircle() {
  if (!currentCircleId) return;

  const circle = currentCircles.find(c => c.id === currentCircleId);
  if (!circle) return;

  if (!confirm(`Are you sure you want to leave "${circle.name}"?\n\nYou will no longer have access to the files in this circle.`)) return;

  try {
    const res = await API.post(`/api/circles/${currentCircleId}/leave`, {});
    if (res.success) {
      showToast(res.message || 'Successfully left the circle!', 'success');
      await loadCircles();
      switchSection('home');
    } else {
      showToast(res.message || 'Failed to leave circle', 'error');
    }
  } catch (e) {
    showToast('Network error', 'error');
  }
}

// ─── Locker Functions ─────────────────────────────────────────────────────────

/**
 * Create a new locker
 */
async function createLocker() {
  const name = document.getElementById('newLockerName')?.value?.trim();
  const desc = document.getElementById('newLockerDesc')?.value?.trim();
  const subject = document.getElementById('lockerSubjectSelect')?.value;

  if (!name) return setMsg('createLockerMsg', 'Please enter a locker name.', 'error');
  if (!currentCircleId) return setMsg('createLockerMsg', 'No circle selected.', 'error');

  clearMsg('createLockerMsg');
  setButtonLoading('createLockerSubmit', true);

  try {
    const data = { circle_id: currentCircleId, name, description: desc };

    // Include subject for BTW rooms
    const circle = currentCircles.find(c => c.id === currentCircleId);
    if (circle && circle.type === 'btw') {
      data.subject = subject;
    }

    const res = await API.post('/api/lockers/create', data);
    if (res.success) {
      closeModal('createLockerModal');
      document.getElementById('newLockerName').value = '';
      document.getElementById('newLockerDesc').value = '';
      showToast(res.message || 'Locker created!', 'success');

      // Reload circle to get updated lockers
      await openCircleDetail(currentCircleId);
    } else {
      setMsg('createLockerMsg', res.message || 'Failed to create locker', 'error');
    }
  } catch (e) {
    setMsg('createLockerMsg', 'Network error', 'error');
  } finally {
    setButtonLoading('createLockerSubmit', false, 'Create Locker');
  }
}

/**
 * Open locker view modal
 */
async function openLockerView(lockerId) {
  try {
    const res = await API.get(`/api/locker/${lockerId}`);
    if (!res.success) return;

    currentLockerId = lockerId;
    currentLocker = res.locker;

    document.getElementById('lockerViewName').textContent = currentLocker.name;
    document.getElementById('lockerViewDesc').textContent = currentLocker.description || 'No description';

    renderLockerFiles(currentLocker);
    openModal('lockerViewModal');
  } catch (e) {
    showToast('Failed to load locker', 'error');
  }
}

/**
 * Render files inside a locker
 */
function renderLockerFiles(locker) {
  const container = document.getElementById('lockerFiles');
  let files = locker.files || [];

  // Sort files by uploaded_at descending (newest first)
  files = [...files].sort((a, b) => {
    const dateA = new Date(a.uploaded_at || a.uploaded || 0);
    const dateB = new Date(b.uploaded_at || b.uploaded || 0);
    return dateB - dateA;
  });

  if (!files.length) {
    container.innerHTML = `<div class="empty-state"><span>📭</span><p>No files in this locker yet</p></div>`;
    return;
  }

  container.innerHTML = files.map(f => `
    <div class="file-row" data-file-id="${f.id}">
      <span class="file-row-icon">${getFileIcon(f.ext)}</span>
      <div class="file-row-info">
        <div class="file-row-name">${escHtml(f.name)}</div>
        <div class="file-row-meta">${f.size_display || f.size} · Uploaded ${formatDate(f.uploaded_at || f.uploaded)} · by ${escHtml(f.uploaded_by)}</div>
      </div>
      <div class="file-actions">
        <button class="btn-file-action btn-view" onclick="viewFile('${f.id}')" title="View file">👁️</button>
        <button class="btn-file-action btn-download" onclick="downloadFile('${f.id}')" title="Download">⬇️</button>
        <button class="btn-delete-file" onclick="deleteFile('${f.id}')" title="Delete file">🗑️</button>
      </div>
    </div>
  `).join('');
}

/**
 * Delete a locker (only creator can delete)
 */
async function deleteLocker() {
  if (!currentLockerId) return;

  if (!confirm(`Are you sure you want to delete "${currentLocker.name}"?\n\nAll files in this locker will also be deleted.`)) return;

  try {
    const res = await API.post(`/api/locker/${currentLockerId}/delete`, {});
    if (res.success) {
      showToast(res.message || 'Locker deleted!', 'success');
      closeModal('lockerViewModal');
      currentLockerId = null;
      currentLocker = null;

      // Reload circle to get updated lockers
      await openCircleDetail(currentCircleId);
    } else {
      showToast(res.message || 'Failed to delete locker', 'error');
    }
  } catch (e) {
    showToast('Network error', 'error');
  }
}

/**
 * Render lockers grid
 */
function renderLockers(lockers, circleType) {
  // Use the correct container based on circle type
  const containerId = circleType === 'btw' ? 'btwLockers' : 'vaultLockers';
  const container = document.getElementById(containerId);
  if (!container) return;

  if (!lockers || !lockers.length) {
    container.innerHTML = '';
    return;
  }

  container.innerHTML = lockers.map(l => `
    <div class="locker-card" data-locker-id="${l.id}" onclick="openLockerView('${l.id}')" style="--locker-color: ${l.color}; --locker-bg: ${l.color}22">
      <div class="locker-card-icon">🔐</div>
      <div class="locker-card-name">${escHtml(l.name)}</div>
      <div class="locker-card-desc">${escHtml(l.description || 'No description')}</div>
      <div class="locker-card-meta">
        <span class="locker-file-count">📄 ${l.files || 0} files</span>
        ${l.subject ? `<span class="locker-subject">· ${escHtml(l.subject)}</span>` : ''}
      </div>
    </div>
  `).join('');
}

/**
 * Upload file to a locker
 */
function uploadToLocker(lockerId) {
  uploadLockerId = lockerId;
  uploadCircleType = currentLocker?.circle_id ? 
    (currentCircles.find(c => c.id === currentLocker.circle_id)?.type || 'vault') : 'vault';
  
  // Set upload modal subtitle
  const lockerName = currentLocker?.name || 'Locker';
  document.getElementById('uploadModalSub').textContent = `Upload to "${lockerName}"`;
  document.getElementById('uploadClassification').style.display = 'none';
  
  openModal('uploadModal');
}

/**
 * Reset locker form
 */
function resetLockerForm() {
  document.getElementById('newLockerName').value = '';
  document.getElementById('newLockerDesc').value = '';
  document.getElementById('lockerSubjectSelect').value = 'General';
  document.getElementById('createLockerMsg').textContent = '';
}

// ─── Logout ───────────────────────────────────────────────────────────────────

async function logout() {
  try {
    await API.post('/api/logout', {});
  } catch (e) {}
  window.location.href = '/';
}

// ─── Sidebar Navigation ───────────────────────────────────────────────────────

function switchSection(section) {
  document.querySelectorAll('.content-section').forEach(s => s.classList.remove('active'));
  const target = document.getElementById(`section-${section}`);
  if (target) target.classList.add('active');

  document.querySelectorAll('.nav-item').forEach(n => {
    n.classList.toggle('active', n.dataset.section === section);
  });
}

function bindSidebar() {
  document.querySelectorAll('.nav-item[data-section]').forEach(btn => {
    btn.addEventListener('click', () => {
      const section = btn.dataset.section;
      if (section === 'create') {
        openModal('createCircleModal');
      } else if (section === 'join') {
        openModal('joinCircleModal');
      } else {
        switchSection(section);
      }
    });
  });
}

// ─── Topbar Bindings ──────────────────────────────────────────────────────────

function bindTopbar() {
  document.getElementById('ghBtn')?.addEventListener('click', () => openModal('ghModal'));
  document.getElementById('ghClose')?.addEventListener('click', () => closeModal('ghModal'));

  document.getElementById('friendsBtn')?.addEventListener('click', () => {
    loadFriends();
    loadFriendRequests();
    openModal('friendsModal');
  });
  document.getElementById('friendsClose')?.addEventListener('click', () => closeModal('friendsModal'));
  document.getElementById('addFriendBtn')?.addEventListener('click', () => {
    const email = document.getElementById('addFriendInput').value.trim();
    addFriend(email);
  });
  document.getElementById('addFriendInput')?.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      const email = document.getElementById('addFriendInput').value.trim();
      addFriend(email);
    }
  });

  document.getElementById('logoutBtn')?.addEventListener('click', logout);
  document.getElementById('navProfile')?.addEventListener('click', () => {
    switchSection('profile');
    document.getElementById('userDropdown')?.classList.remove('open');
  });

  document.getElementById('homeCreateBtn')?.addEventListener('click', () => openModal('createCircleModal'));
  document.getElementById('backToHome')?.addEventListener('click', () => switchSection('home'));
  document.getElementById('leaveCircleBtn')?.addEventListener('click', () => leaveCircle());
}

// ─── Modal Bindings ───────────────────────────────────────────────────────────

function bindModals() {
  document.getElementById('createCircleClose')?.addEventListener('click', () => closeModal('createCircleModal'));
  document.getElementById('joinCircleClose')?.addEventListener('click', () => closeModal('joinCircleModal'));
  document.getElementById('friendsClose')?.addEventListener('click', () => closeModal('friendsModal'));
  document.getElementById('createCircleSubmit')?.addEventListener('click', createCircle);
  document.getElementById('joinCircleSubmit')?.addEventListener('click', joinCircle);

  // Locker modal bindings
  document.getElementById('createLockerClose')?.addEventListener('click', () => {
    closeModal('createLockerModal');
    resetLockerForm();
  });
  document.getElementById('lockerViewClose')?.addEventListener('click', () => {
    closeModal('lockerViewModal');
    currentLockerId = null;
    currentLocker = null;
  });
  document.getElementById('createLockerSubmit')?.addEventListener('click', createLocker);
  document.getElementById('lockerUploadBtn')?.addEventListener('click', () => {
    closeModal('lockerViewModal');
    // Open upload modal with locker context
    uploadToLocker(currentLockerId);
  });
  document.getElementById('lockerDeleteBtn')?.addEventListener('click', deleteLocker);

  // Circle type selector
  document.querySelectorAll('.type-option').forEach(opt => {
    opt.addEventListener('click', () => {
      document.querySelectorAll('.type-option').forEach(o => o.classList.remove('active'));
      opt.classList.add('active');
      const radio = opt.querySelector('input[type="radio"]');
      if (radio) radio.checked = true;
    });
  });
}

// ─── User Dropdown ────────────────────────────────────────────────────────────

function bindUserDropdown() {
  const chip = document.getElementById('userChip');
  const dropdown = document.getElementById('userDropdown');
  
  chip?.addEventListener('click', (e) => {
    e.stopPropagation();
    dropdown?.classList.toggle('open');
  });

  document.addEventListener('click', () => dropdown?.classList.remove('open'));
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function escHtml(str) {
  return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(dateString) {
  if (!dateString) return 'recently';
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now - date;
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return 'just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function getFileIcon(ext) {
  const icons = {
    'pdf': '📑', 'png': '🖼️', 'jpg': '🖼️', 'jpeg': '🖼️',
    'gif': '🎞️', 'bmp': '🖼️', 'webp': '🖼️', 'txt': '📝',
    'md': '✍️', 'csv': '📊', 'docx': '📋'
  };
  return icons[ext?.toLowerCase()] || '📄';
}

/**
 * Delete a file from a circle
 */
async function deleteFile(fileId) {
  if (!confirm('Are you sure you want to delete this file?\n\n• As uploader: File will be deleted for ALL members\n• As member: File will be hidden only for you')) return;

  try {
    const res = await API.post(`/api/file/${fileId}/delete`, {});
    if (res.success) {
      const message = res.is_hard_delete ? 'File deleted for all members!' : 'File removed from your view';
      showToast(message, 'success');
      // Reload circle files
      if (currentCircleId) {
        const circleIndex = currentCircles.findIndex(c => c.id === currentCircleId);
        if (circleIndex !== -1) {
          await loadCircleFiles(currentCircleId, currentCircles[circleIndex].type);
        }
      }
    } else {
      showToast(res.message || 'Failed to delete file', 'error');
    }
  } catch (e) {
    showToast('Network error', 'error');
  }
}

/**
 * Download a file
 */
function downloadFile(fileId) {
  window.open(`/api/file/${fileId}/download`, '_blank');
}

/**
 * View/open a file in browser
 */
function viewFile(fileId) {
  window.open(`/api/file/${fileId}/view`, '_blank');
}

// ─── Upload Functions ─────────────────────────────────────────────────────────

function bindUpload() {
  const modal = document.getElementById('uploadModal');
  const dropzone = document.getElementById('uploadDropzone');
  const fileInput = document.getElementById('uploadFileInput');
  const clearBtn = document.getElementById('uploadClearBtn');
  const submitBtn = document.getElementById('uploadSubmit');
  const classificationDiv = document.getElementById('uploadClassification');
  const subjectSelector = document.getElementById('subjectSelector');
  const classifyOptions = document.querySelectorAll('.classification-option');

  // Open upload modal for vault
  document.getElementById('vaultUploadBtn')?.addEventListener('click', () => {
    console.log('Vault upload clicked - currentCircleId:', currentCircleId);
    if (!currentCircleId) {
      showToast('Please open a circle first', 'warning');
      return;
    }
    uploadCircleType = 'vault';
    uploadLockerId = null;
    document.getElementById('uploadModalSub').textContent = `Upload to vault`;
    classificationDiv.style.display = 'none';
    openModal('uploadModal');
  });

  // Open upload modal for BTW room
  document.getElementById('btwUploadBtn')?.addEventListener('click', () => {
    console.log('BTW upload clicked - currentCircleId:', currentCircleId);
    if (!currentCircleId) {
      showToast('Please open a circle first', 'warning');
      return;
    }
    uploadCircleType = 'btw';
    uploadLockerId = null;
    document.getElementById('uploadModalSub').textContent = `Upload to BTW room (auto-classified by subject)`;
    classificationDiv.style.display = 'block';
    openModal('uploadModal');
  });

  // Create locker buttons
  document.getElementById('vaultCreateLockerBtn')?.addEventListener('click', () => {
    uploadCircleType = 'vault';
    document.getElementById('lockerSubjectGroup').style.display = 'none';
    openModal('createLockerModal');
  });

  document.getElementById('btwCreateLockerBtn')?.addEventListener('click', () => {
    uploadCircleType = 'btw';
    document.getElementById('lockerSubjectGroup').style.display = 'block';
    openModal('createLockerModal');
  });

  // Close modal
  document.getElementById('uploadClose')?.addEventListener('click', () => {
    closeModal('uploadModal');
    resetUploadForm();
  });

  // Drag & drop
  dropzone?.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropzone.classList.add('drag-over');
  });
  dropzone?.addEventListener('dragleave', () => {
    dropzone.classList.remove('drag-over');
  });
  dropzone?.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) handleUploadFileSelect(file);
  });

  fileInput?.addEventListener('change', (e) => {
    if (e.target.files[0]) handleUploadFileSelect(e.target.files[0]);
  });

  // Clear selected file
  clearBtn?.addEventListener('click', () => {
    resetUploadSelection();
  });

  // Classification mode toggle
  classifyOptions.forEach(opt => {
    opt.addEventListener('click', () => {
      classifyOptions.forEach(o => o.classList.remove('active'));
      opt.classList.add('active');
      const radio = opt.querySelector('input[type="radio"]');
      if (radio) {
        radio.checked = true;
        uploadClassifyMode = radio.value;
      }
      // Show/hide subject selector
      if (uploadClassifyMode === 'manual') {
        subjectSelector.style.display = 'block';
      } else {
        subjectSelector.style.display = 'none';
      }
    });
  });

  // Submit upload
  submitBtn?.addEventListener('click', handleUploadSubmit);
}

function handleUploadFileSelect(file) {
  uploadSelectedFile = file;
  const ext = file.name.split('.').pop().toLowerCase();

  document.getElementById('uploadSelectedIcon').textContent = getFileIcon(ext);
  document.getElementById('uploadSelectedName').textContent = file.name;
  document.getElementById('uploadSelectedSize').textContent = formatBytes(file.size);

  document.getElementById('uploadDropzone').style.display = 'none';
  document.getElementById('uploadSelected').style.display = 'block';
  document.getElementById('uploadSubmit').disabled = false;
}

function resetUploadSelection() {
  uploadSelectedFile = null;
  document.getElementById('uploadFileInput').value = '';
  document.getElementById('uploadSelected').style.display = 'none';
  document.getElementById('uploadDropzone').style.display = 'flex';
  document.getElementById('uploadSubmit').disabled = true;
}

function resetUploadForm() {
  resetUploadSelection();
  uploadClassifyMode = 'auto';
  document.getElementById('subjectSelector').style.display = 'none';
  document.querySelectorAll('.classification-option').forEach(o => o.classList.remove('active'));
  document.querySelector('.classification-option[data-mode="auto"]').classList.add('active');
  document.getElementById('uploadMsg').textContent = '';
}

async function handleUploadSubmit() {
  console.log('handleUploadSubmit called');
  console.log('- uploadSelectedFile:', uploadSelectedFile);
  console.log('- currentCircleId:', currentCircleId);
  console.log('- uploadLockerId:', uploadLockerId);
  console.log('- uploadCircleType:', uploadCircleType);
  
  if (!uploadSelectedFile) {
    return setMsg('uploadMsg', 'Please select a file first.', 'error');
  }
  if (!currentCircleId && !uploadLockerId) {
    return setMsg('uploadMsg', 'No circle selected. Please open a circle first.', 'error');
  }

  clearMsg('uploadMsg');
  setButtonLoading('uploadSubmit', true);

  try {
    const formData = new FormData();
    formData.append('file', uploadSelectedFile);

    // Use locker's circle_id if uploading to locker, otherwise use currentCircleId
    const circleIdToUse = uploadLockerId ? (currentLocker?.circle_id || currentCircleId) : currentCircleId;
    
    console.log('- circleIdToUse:', circleIdToUse);
    
    if (!circleIdToUse) {
      throw new Error('No circle selected. Please open a circle first.');
    }
    
    formData.append('circle_id', circleIdToUse);

    // Add locker_id if uploading to a locker
    if (uploadLockerId) {
      formData.append('locker_id', uploadLockerId);
    }

    let endpoint = '/api/upload';
    if (uploadCircleType === 'btw' && !uploadLockerId) {
      endpoint = '/api/upload/btw';
      formData.append('auto_classify', uploadClassifyMode === 'auto' ? 'true' : 'false');
      if (uploadClassifyMode === 'manual') {
        const subject = document.getElementById('subjectSelect').value;
        formData.append('subject', subject);
      }
    } else if (uploadCircleType === 'btw' && uploadLockerId) {
      // For BTW with locker, use the btw endpoint but locker handles subject
      endpoint = '/api/upload/btw';
    }
    
    console.log('- endpoint:', endpoint);
    console.log('- formData circle_id:', formData.get('circle_id'));

    const res = await fetch(endpoint, { method: 'POST', body: formData });

    // Check if response is JSON before parsing
    const contentType = res.headers.get('content-type');
    if (!contentType || !contentType.includes('application/json')) {
      const text = await res.text();
      console.error('Server returned non-JSON response:', text.substring(0, 1000));
      // Try to extract error message from HTML error page
      const errorMatch = text.match(/<title>([^<]+)<\/title>/);
      const errorMsg = errorMatch ? errorMatch[1].trim() : 'Server error';
      throw new Error(errorMsg);
    }

    const result = await res.json();

    if (!res.ok) {
      throw new Error(result.message || 'Upload failed');
    }

    if (result.success) {
      showToast(result.message, 'success');
      closeModal('uploadModal');
      resetUploadForm();
      
      // Reload appropriate view
      if (uploadLockerId) {
        // Reload locker view
        await openLockerView(uploadLockerId);
        uploadLockerId = null;
      } else {
        // Reload circle files
        const circleIndex = currentCircles.findIndex(c => c.id === currentCircleId);
        if (circleIndex !== -1) {
          await loadCircleFiles(currentCircleId, currentCircles[circleIndex].type);
        }
      }
    } else {
      setMsg('uploadMsg', result.message || 'Upload failed', 'error');
    }
  } catch (e) {
    console.error('Upload error:', e);
    setMsg('uploadMsg', e.message || 'Network error', 'error');
  } finally {
    setButtonLoading('uploadSubmit', false, 'Upload File');
  }
}
