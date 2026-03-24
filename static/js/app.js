/* EMS Global JavaScript */

// ── Auto-dismiss flash messages after 4s ──────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  const alerts = document.querySelectorAll('.alert-ems');
  alerts.forEach(function (el) {
    setTimeout(function () {
      el.style.transition = 'opacity .5s ease, max-height .5s ease';
      el.style.opacity = '0';
      el.style.maxHeight = '0';
      el.style.overflow = 'hidden';
      setTimeout(function () { el.remove(); }, 500);
    }, 4000);
  });
});

// ── Live clock (used on multiple pages) ───────────────────────────────────
function startClock(clockId, dateId) {
  const clockEl = document.getElementById(clockId);
  const dateEl  = document.getElementById(dateId);
  if (!clockEl) return;
  function tick() {
    const now = new Date();
    if (clockEl) clockEl.textContent = now.toLocaleTimeString();
    if (dateEl)  dateEl.textContent  = now.toLocaleDateString('en-US', {
      weekday: 'long', year: 'numeric', month: 'long', day: 'numeric'
    });
  }
  tick();
  setInterval(tick, 1000);
}

// ── Confirm before destructive actions ────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      if (!confirm(el.dataset.confirm)) e.preventDefault();
    });
  });
});

// ── Tab switching (generic) ───────────────────────────────────────────────
function showTab(name, btn) {
  document.querySelectorAll('.tab-content').forEach(function (t) {
    t.style.display = 'none';
  });
  document.querySelectorAll('.tab-btn').forEach(function (b) {
    b.classList.remove('active');
  });
  const tab = document.getElementById('tab-' + name);
  if (tab) tab.style.display = 'block';
  if (btn) btn.classList.add('active');
}

// ── Modal helpers ─────────────────────────────────────────────────────────
function openModal(id) {
  document.getElementById(id).classList.add('show');
}
function closeModal(id) {
  document.getElementById(id).classList.remove('show');
}

// Close modals on backdrop click
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.modal-backdrop-custom').forEach(function (m) {
    m.addEventListener('click', function (e) {
      if (e.target === m) m.classList.remove('show');
    });
  });
});

// ── Leave date auto-calculate days ────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  const start = document.querySelector('[name="start_date"]');
  const end   = document.querySelector('[name="end_date"]');
  const info  = document.getElementById('daysInfo');
  if (!start || !end) return;

  function updateDays() {
    if (!start.value || !end.value) return;
    const s = new Date(start.value);
    const e = new Date(end.value);
    const days = Math.max(1, Math.round((e - s) / 86400000) + 1);
    if (info) info.textContent = days + ' day' + (days !== 1 ? 's' : '');
    if (e < s) end.style.borderColor = '#EF4444';
    else end.style.borderColor = '';
  }
  start.addEventListener('change', updateDays);
  end.addEventListener('change', updateDays);
});
