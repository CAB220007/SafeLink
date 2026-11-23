const API = '';

// ===== HELPERS =====
function getToken() { return localStorage.getItem('token'); }
function setToken(t) { localStorage.setItem('token', t); }
function clearToken() { localStorage.removeItem('token'); }

function showError(msg, id = 'error-box') {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 5000);
}

function showSuccess(msg, id = 'success-box') {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 5000);
}

async function api(path, options = {}) {
    const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
    const token = getToken();
    if (token) headers['Authorization'] = 'Bearer ' + token;

    const res = await fetch(API + path, { ...options, headers });
    if (res.status === 204) return null;

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
        const detail = data.detail || 'Unbekannter Fehler';
        throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
    }
    return data;
}

// ===== AUTH PAGE =====
function switchTab(tab) {
    document.getElementById('tab-login').classList.toggle('active', tab === 'login');
    document.getElementById('tab-register').classList.toggle('active', tab === 'register');
    document.getElementById('login-form').style.display = tab === 'login' ? 'block' : 'none';
    document.getElementById('register-form').style.display = tab === 'register' ? 'block' : 'none';
    document.getElementById('error-box').classList.remove('show');
    document.getElementById('success-box').classList.remove('show');
}

const loginForm = document.getElementById('login-form');
if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('login-email').value;
        const password = document.getElementById('login-password').value;
        try {
            const data = await api('/auth/login', {
                method: 'POST',
                body: JSON.stringify({ email, password })
            });
            setToken(data.access_token);
            window.location.href = '/dashboard';
        } catch (err) {
            showError(err.message);
        }
    });
}

const registerForm = document.getElementById('register-form');
if (registerForm) {
    registerForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('register-email').value;
        const password = document.getElementById('register-password').value;
        try {
            const data = await api('/auth/register', {
                method: 'POST',
                body: JSON.stringify({ email, password })
            });
            setToken(data.access_token);
            showSuccess('Konto erstellt! Du wirst weitergeleitet...');
            setTimeout(() => window.location.href = '/dashboard', 800);
        } catch (err) {
            showError(err.message);
        }
    });
}

// ===== DASHBOARD =====
async function initDashboard() {
    if (!getToken()) {
        window.location.href = '/';
        return;
    }
    try {
        const user = await api('/auth/me');
        document.getElementById('user-email').textContent = user.email;
        await Promise.all([loadContacts(), loadDevices()]);
    } catch (err) {
        clearToken();
        window.location.href = '/';
    }
}

function logout() {
    clearToken();
    window.location.href = '/';
}

// --- Kontakte ---
async function loadContacts() {
    const list = document.getElementById('contacts-list');
    try {
        const contacts = await api('/contacts');
        if (!contacts.length) {
            list.innerHTML = '<div class="empty-state">Noch keine Kontakte. Leg den ersten an!</div>';
            return;
        }
                list.innerHTML = contacts.map(c => `
            <div class="item">
                <div class="item-info">
                    <div class="item-title">${escapeHtml(c.name)} <span class="badge">Prio ${c.priority}</span></div>
                    <div class="item-subtitle">
                        📞 ${escapeHtml(c.phone)}
                        ${c.email ? `<br>📧 ${escapeHtml(c.email)}` : ''}
                    </div>
                </div>
                <div class="item-actions">
                    <button class="icon-btn delete" onclick="deleteContact(${c.id})">Löschen</button>
                </div>
            </div>
        `).join('');
    } catch (err) {
        list.innerHTML = '<div class="empty-state">Fehler: ' + err.message + '</div>';
    }
}

async function deleteContact(id) {
    if (!confirm('Kontakt wirklich löschen?')) return;
    try {
        await api('/contacts/' + id, { method: 'DELETE' });
        await loadContacts();
    } catch (err) {
        alert('Fehler: ' + err.message);
    }
}

function openContactModal() {
    document.getElementById('contact-modal').classList.add('show');
    document.getElementById('contact-name').value = '';
    document.getElementById('contact-phone').value = '';
    document.getElementById('contact-email').value = '';
    document.getElementById('contact-priority').value = '1';
}

async function saveContact() {
    const name = document.getElementById('contact-name').value.trim();
    const phone = document.getElementById('contact-phone').value.trim();
    const email = document.getElementById('contact-email').value.trim();
    const priority = parseInt(document.getElementById('contact-priority').value, 10);

    if (!name || !phone) {
        showError('Bitte Name und Telefonnummer ausfüllen.', 'contact-error');
        return;
    }
    const body = { name, phone, priority };
    if (email) body.email = email;

    try {
        await api('/contacts', {
            method: 'POST',
            body: JSON.stringify(body)
        });
        closeModal('contact-modal');
        await loadContacts();
    } catch (err) {
        showError(err.message, 'contact-error');
    }
}
// --- Geräte ---
async function loadDevices() {
    const list = document.getElementById('devices-list');
    try {
        const devices = await api('/devices');
        if (!devices.length) {
            list.innerHTML = '<div class="empty-state">Noch keine Geräte. Erstell dein erstes ESP32!</div>';
            return;
        }
        list.innerHTML = devices.map(d => `
            <div class="item">
                <div class="item-info">
                    <div class="item-title">${escapeHtml(d.name)}</div>
                    <div class="item-subtitle" title="${d.device_token}">Token: ${d.device_token.slice(0, 16)}...</div>
                </div>
                <div class="item-actions">
                    <button class="icon-btn" onclick="copyToken('${d.device_token}')">Kopieren</button>
                    <button class="icon-btn delete" onclick="deleteDevice(${d.id})">Löschen</button>
                </div>
            </div>
        `).join('');
    } catch (err) {
        list.innerHTML = '<div class="empty-state">Fehler: ' + err.message + '</div>';
    }
}

async function deleteDevice(id) {
    if (!confirm('Gerät wirklich löschen? Alle Alarme dieses Geräts werden auch gelöscht.')) return;
    try {
        await api('/devices/' + id, { method: 'DELETE' });
        await loadDevices();
    } catch (err) {
        alert('Fehler: ' + err.message);
    }
}

function openDeviceModal() {
    document.getElementById('device-modal').classList.add('show');
    document.getElementById('device-name').value = 'Mein ESP32';
}

async function saveDevice() {
    const name = document.getElementById('device-name').value.trim();
    if (!name) {
        showError('Bitte Namen eingeben.', 'device-error');
        return;
    }
    try {
        await api('/devices', {
            method: 'POST',
            body: JSON.stringify({ name })
        });
        closeModal('device-modal');
        await loadDevices();
    } catch (err) {
        showError(err.message, 'device-error');
    }
}

function copyToken(token) {
    navigator.clipboard.writeText(token);
    alert('Token kopiert! Den brauchst du für den ESP32.');
}

// --- Utils ---
function closeModal(id) {
    document.getElementById(id).classList.remove('show');
}

function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
async function triggerTestAlarm() {
    try {
        const devices = await api('/devices');
        if (!devices.length) {
            alert('Du hast noch kein Gerät. Erstell erst eins!');
            return;
        }
        const device = devices[0];

        if (!confirm(`Test-Alarm für "${device.name}" auslösen?\n\nEs wird eine E-Mail an deinen Notfallkontakt gesendet.`)) {
            return;
        }

        const res = await fetch('/alarm', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Device-Token': device.device_token,
            },
            body: JSON.stringify({ message: 'Test-Alarm vom Dashboard' }),
        });

        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || `HTTP ${res.status}`);
        }

        alert('✅ Alarm ausgelöst! E-Mail wurde versendet. Schau in dein Postfach (auch Spam).');
    } catch (err) {
        alert('❌ Fehler: ' + err.message);
    }
}
if (document.getElementById('contacts-list')) {
    initDashboard();
}