// Tab input: hanya panel aktif yang dikirim, panel lain di-disable.
(function () {
  const tabs = [...document.querySelectorAll('[data-tab]')];
  const panels = [...document.querySelectorAll('[data-panel]')];
  const kind = document.getElementById('kind');
  if (!tabs.length) return;

  function select(key, focus) {
    tabs.forEach((t) => {
      const on = t.dataset.tab === key;
      t.setAttribute('aria-selected', on);
      t.tabIndex = on ? 0 : -1;
      t.classList.toggle('bg-shiden', on);
      t.classList.toggle('border-shiden', on);
      t.classList.toggle('text-white', on);
      t.classList.toggle('bg-panel', !on);
      t.classList.toggle('border-edge', !on);
      t.classList.toggle('text-ink-muted', !on);
      t.classList.toggle('hover:text-ink', !on);
      if (on && focus) t.focus();
    });
    panels.forEach((p) => {
      const on = p.dataset.panel === key;
      p.hidden = !on;
      p.querySelectorAll('input, textarea').forEach((el) => (el.disabled = !on));
    });
    kind.value = key;
  }

  tabs.forEach((t, i) => {
    t.addEventListener('click', () => select(t.dataset.tab));
    t.addEventListener('keydown', (e) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (step) select(tabs[(i + step + tabs.length) % tabs.length].dataset.tab, true);
    });
  });

  select('text');
})();

// Area upload: klik atau tarik file, nama file ditampilkan.
document.querySelectorAll('[data-drop]').forEach((zone) => {
  const input = zone.querySelector('input[type=file]');
  const name = zone.querySelector('[data-filename]');
  const show = () => (name.textContent = input.files[0] ? input.files[0].name : '');
  const hover = (on) => zone.classList.toggle('border-shiden-light', on);
  input.addEventListener('change', show);
  zone.addEventListener('dragover', (e) => { e.preventDefault(); hover(true); });
  zone.addEventListener('dragleave', () => hover(false));
  zone.addEventListener('drop', (e) => {
    e.preventDefault();
    hover(false);
    input.files = e.dataTransfer.files;
    show();
  });
});

// Layar pembuka: Mulai/Play menyimpan penanda sesi lalu menampilkan alat utama. Kembali membalikkannya.
(function () {
  const play = document.getElementById('play');
  if (!play) return;
  const root = document.documentElement;
  if (root.hasAttribute('data-intro')) play.focus();
  play.addEventListener('click', () => {
    try { sessionStorage.setItem('shiden-intro', '1'); } catch (e) {}
    root.removeAttribute('data-intro');
    document.querySelector('[role="tab"][aria-selected="true"]').focus();
  });
  document.getElementById('back-wrap').hidden = false;
  document.getElementById('back').addEventListener('click', () => {
    try { sessionStorage.removeItem('shiden-intro'); } catch (e) {}
    root.setAttribute('data-intro', '');
    play.focus();
  });
})();

// Loading: tampilkan bar blok dan nonaktifkan tombol sampai halaman hasil terbuka.
(function () {
  const form = document.querySelector('form[action="/api/analyze"]');
  if (!form) return;
  const loading = document.getElementById('loading');
  const submit = document.getElementById('check-btn');
  const dots = document.getElementById('dots');
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let timer;
  form.addEventListener('submit', () => {
    loading.hidden = false;
    submit.disabled = true;
    if (still) return; // tanpa animasi: cukup teks "Menganalisis…" statis
    let n = 0;
    timer = setInterval(() => (dots.textContent = '.'.repeat(++n % 4)), 400);
  });
  // Kembali dari halaman hasil lewat tombol Back browser: halaman dipulihkan dari cache, reset loading.
  window.addEventListener('pageshow', (e) => {
    if (!e.persisted) return;
    clearInterval(timer);
    loading.hidden = true;
    submit.disabled = false;
    dots.textContent = '…';
  });
})();

// Mode Teknis: buka-tutup panel.
(function () {
  const btn = document.getElementById('tech-toggle');
  if (!btn) return;
  const panel = document.getElementById(btn.getAttribute('aria-controls'));
  btn.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') !== 'true';
    btn.setAttribute('aria-expanded', open);
    panel.hidden = !open;
    btn.querySelector('[data-chevron="down"]').hidden = open;
    btn.querySelector('[data-chevron="up"]').hidden = !open;
  });
})();

// Salin IOC: nilai lengkap (sudah di-defang) disalin, bukan versi yang dipotong.
document.querySelectorAll('[data-copy]').forEach((btn) => {
  btn.addEventListener('click', async () => {
    const status = document.getElementById('copy-status');
    try {
      await navigator.clipboard.writeText(btn.dataset.copy);
      status.textContent = status.dataset.copied;
    } catch (e) {}
  });
});
