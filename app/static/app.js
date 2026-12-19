// Suara pixel: semua bunyi dibuat Web Audio (gelombang square/triangle seperti chip 8-bit), tanpa file audio.
// Tombol volume hanya mematikan musik, efek klik dan jingle tetap bunyi. Pilihan disimpan di localStorage.
const sound = (() => {
  let on = true; // musik
  try { on = localStorage.getItem('shiden-music') !== 'off'; } catch (e) {}
  let ctx, music, tick;
  const hz = (m) => 440 * 2 ** ((m - 69) / 12);

  // Browser baru mengizinkan suara setelah user klik atau menekan tombol, jadi AudioContext dibuat saat itu.
  function audio() {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!ctx && AC) ctx = new AC();
    if (ctx && ctx.state === 'suspended') ctx.resume();
    return ctx;
  }

  // Satu nada; volume turun cepat di akhir supaya tidak ada bunyi "klik".
  function note(freq, at, dur, type, vol) {
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = type;
    o.frequency.value = freq;
    g.gain.setValueAtTime(vol, at);
    g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
    o.connect(g);
    g.connect(ctx.destination);
    o.start(at);
    o.stop(at + dur);
  }

  // Nada berurutan: [nomor MIDI, durasi detik].
  function seq(notes, type = 'square', vol = 0.06) {
    if (!audio()) return;
    let t = ctx.currentTime;
    notes.forEach(([m, d]) => { note(hz(m), t, d, type, vol); t += d; });
  }

  const sfx = {
    click: () => seq([[84, 0.03], [91, 0.04]], 'square', 0.04),
    nav: () => seq([[72, 0.05], [76, 0.05], [79, 0.05], [84, 0.08]]),
    safe: () => seq([[72, 0.08], [76, 0.08], [79, 0.08], [84, 0.24]]),
    warn: () => seq([[79, 0.1], [75, 0.1], [79, 0.1], [75, 0.2]]),
    danger: () => seq([[67, 0.12], [63, 0.12], [60, 0.12], [55, 0.3]]),
    error: () => seq([[57, 0.1], [52, 0.25]]),
  };

  // Ketukan analisis tiap 200 ms, sama dengan satu blok bar loading (20 blok per 4 detik); blok terakhir lebih tinggi.
  function analyzing(start) {
    clearInterval(tick);
    if (!start) return;
    let n = 0;
    tick = setInterval(() => {
      n = (n + 1) % 20;
      seq([[n === 0 ? 96 : n % 2 ? 84 : 89, 0.03]], 'square', 0.03);
    }, 200);
  }

  // Musik latar: loop 4 bar (Am F C G), bas triangle + melodi square, 8 langkah per bar.
  const BASS = [45, 41, 48, 43];
  const LEAD = [
    69, 0, 72, 74, 76, 0, 74, 72,
    72, 0, 69, 0, 65, 67, 69, 0,
    67, 0, 72, 76, 79, 0, 76, 74,
    74, 0, 71, 0, 67, 0, 69, 0,
  ];
  const STEP = 0.2; // detik per langkah
  let step = 0;
  let nextAt = 0;

  // Dijadwalkan 300 ms ke depan supaya timer JS yang telat tidak membuat musik tersendat.
  function schedule() {
    // Tab di latar belakang membuat timer lambat; lompati nada yang terlewat daripada dimainkan bertumpuk.
    if (nextAt < ctx.currentTime) nextAt = ctx.currentTime + 0.05;
    while (nextAt < ctx.currentTime + 0.3) {
      note(hz(BASS[Math.floor(step / 8) % 4] + (step % 2) * 12), nextAt, STEP * 0.9, 'triangle', 0.08);
      const m = LEAD[step % 32];
      if (m) note(hz(m), nextAt, STEP * 0.8, 'square', 0.025);
      nextAt += STEP;
      step++;
    }
  }

  function playMusic() {
    if (music || !on || !audio()) return;
    nextAt = 0;
    music = setInterval(schedule, 100);
  }

  function set(value) {
    on = value;
    try { localStorage.setItem('shiden-music', on ? 'on' : 'off'); } catch (e) {}
    if (on) return playMusic();
    clearInterval(music);
    music = null;
  }

  return { sfx, analyzing, playMusic, set, get on() { return on; } };
})();

// Animasi masuk layar. Kelas dilepas dulu supaya animasi bisa diulang di elemen yang sama.
function enter(el) {
  if (!el) return;
  el.classList.remove('px-enter');
  void el.offsetWidth;
  el.classList.add('px-enter');
}

// Pindah halaman tanpa reload: <body> ditukar dengan halaman baru, jadi musik tidak berhenti.
// Skrip di <body> baru tidak dijalankan ulang (hasil DOMParser memang inert); init() yang memasang ulang semuanya.
function show(html, url) {
  const doc = new DOMParser().parseFromString(html, 'text/html');
  document.title = doc.title;
  document.documentElement.lang = doc.documentElement.lang;
  document.body.replaceChildren(...doc.body.childNodes);
  if (url) history.pushState({ html }, '', url);
  window.scrollTo(0, 0);
  init();
  const intro = document.documentElement.hasAttribute('data-intro');
  enter(document.getElementById(intro ? 'intro' : 'app'));
}

async function visit(url, push = true) {
  try {
    const res = await fetch(url);
    if (!(res.headers.get('content-type') || '').includes('text/html')) throw new Error('bukan HTML');
    show(await res.text(), push && res.url);
    sound.sfx.nav();
  } catch (e) {
    location.href = url; // gagal: pindah halaman biasa
  }
}

window.addEventListener('popstate', (e) => {
  if (e.state && e.state.html) {
    show(e.state.html);
    sound.sfx.nav();
  } else {
    visit(location.href, false);
  }
});

// Klik apa pun memutar bunyi klik (dan memulai musik di interaksi pertama). Link internal dibuka tanpa reload.
document.addEventListener('pointerdown', () => sound.playMusic());
document.addEventListener('keydown', () => sound.playMusic());
document.addEventListener('click', (e) => {
  if (e.target.closest('button, a, label[data-drop]')) sound.sfx.click();
  const a = e.target.closest('a[href]');
  if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  if (a.target || a.hasAttribute('download') || a.origin !== location.origin || a.pathname.startsWith('/static/')) return;
  if (a.hash && a.pathname === location.pathname && a.search === location.search) return;
  e.preventDefault();
  const fromOptions = !!a.closest('#options'); // ganti bahasa dari panel Opsi: panelnya dibuka lagi di halaman baru
  visit(a.href).then(() => fromOptions && openOptions(true));
});

function init() {
  // Layar pembuka sekali per sesi (di muatan pertama sudah diputuskan skrip di <head> index).
  let seen = '1';
  try { seen = sessionStorage.getItem('shiden-intro'); } catch (e) {}
  document.documentElement.toggleAttribute('data-intro', !!document.getElementById('intro') && !seen);

  initTabs();
  initDrop();
  initIntro();
  initForm();
  initTech();
  initCopy();
  initMusicToggle();
}

// Panel Opsi di layar pembuka menggantikan tombol Mulai/Opsi; fokus dipindah supaya keyboard tetap di panel.
function openOptions(open) {
  const menu = document.getElementById('intro-menu');
  const panel = document.getElementById('options');
  if (!menu || !panel) return;
  menu.hidden = open;
  panel.hidden = !open;
  document.getElementById('options-open').setAttribute('aria-expanded', open);
  enter(open ? panel : menu);
  (open ? panel.querySelector('[aria-current]') || panel.querySelector('a') : document.getElementById('options-open')).focus();
}

// Tab input: hanya panel aktif yang dikirim, panel lain di-disable.
function initTabs() {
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
      if (!step) return;
      select(tabs[(i + step + tabs.length) % tabs.length].dataset.tab, true);
      sound.sfx.click();
    });
  });

  select('text');
}

// Area upload: klik atau tarik file, nama file ditampilkan.
function initDrop() {
  document.querySelectorAll('[data-drop]').forEach((zone) => {
    const input = zone.querySelector('input[type=file]');
    const name = zone.querySelector('[data-filename]');
    const showName = () => (name.textContent = input.files[0] ? input.files[0].name : '');
    const hover = (on) => zone.classList.toggle('border-shiden-light', on);
    input.addEventListener('change', showName);
    zone.addEventListener('dragover', (e) => { e.preventDefault(); hover(true); });
    zone.addEventListener('dragleave', () => hover(false));
    zone.addEventListener('drop', (e) => {
      e.preventDefault();
      hover(false);
      input.files = e.dataTransfer.files;
      showName();
    });
  });
}

// Layar pembuka: Mulai/Play menyimpan penanda sesi lalu menampilkan alat utama. Kembali membalikkannya.
function initIntro() {
  const play = document.getElementById('play');
  if (!play) return;
  const root = document.documentElement;
  if (root.hasAttribute('data-intro')) play.focus();
  play.addEventListener('click', () => {
    try { sessionStorage.setItem('shiden-intro', '1'); } catch (e) {}
    root.removeAttribute('data-intro');
    enter(document.getElementById('app'));
    sound.sfx.nav();
    document.querySelector('[role="tab"][aria-selected="true"]').focus();
  });
  document.getElementById('options-open').addEventListener('click', () => { openOptions(true); sound.sfx.nav(); });
  document.getElementById('options-close').addEventListener('click', () => { openOptions(false); sound.sfx.nav(); });
  document.getElementById('back-wrap').hidden = false;
  document.getElementById('back').addEventListener('click', () => {
    try { sessionStorage.removeItem('shiden-intro'); } catch (e) {}
    root.setAttribute('data-intro', '');
    openOptions(false);
    enter(document.getElementById('intro'));
    sound.sfx.nav();
    play.focus();
  });
}

// Kirim form lewat fetch supaya musik tidak putus. Loading: bar blok + ketukan suara sampai hasil keluar.
function initForm() {
  const form = document.querySelector('form[action="/api/analyze"]');
  if (!form) return;
  const loading = document.getElementById('loading');
  const submit = document.getElementById('check-btn');
  const dots = document.getElementById('dots');
  const error = document.getElementById('form-error');
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = new FormData(form);
    loading.hidden = false;
    error.hidden = true;
    submit.disabled = true;
    let n = 0;
    // tanpa animasi: cukup teks "Menganalisis…" statis
    const timer = still ? null : setInterval(() => (dots.textContent = '.'.repeat(++n % 4)), 400);
    sound.analyzing(true);
    const reset = () => {
      clearInterval(timer);
      sound.analyzing(false);
      loading.hidden = true;
      submit.disabled = false;
      dots.textContent = '…';
    };

    let res;
    try {
      res = await fetch(form.action, { method: 'POST', body: data });
    } catch (err) {
      reset();
      form.submit(); // jaringan bermasalah: kirim biasa, browser yang menampilkan errornya
      return;
    }

    if ((res.headers.get('content-type') || '').includes('text/html')) {
      sound.analyzing(false);
      clearInterval(timer);
      show(await res.text(), location.href);
      const verdict = document.querySelector('[data-verdict]');
      if (verdict) sound.sfx[verdict.dataset.verdict]();
      return;
    }

    // Error API berupa JSON: {"detail": "..."} dari FastAPI, {"error": "..."} dari rate limit.
    reset();
    let msg = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      msg = typeof body.detail === 'string' ? body.detail : body.error || msg;
    } catch (err) {}
    error.textContent = msg;
    error.hidden = false;
    sound.sfx.error();
  });
}

// Mode Teknis: buka-tutup panel.
function initTech() {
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
}

// Salin IOC: nilai lengkap (sudah di-defang) disalin, bukan versi yang dipotong.
function initCopy() {
  document.querySelectorAll('[data-copy]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const status = document.getElementById('copy-status');
      try {
        await navigator.clipboard.writeText(btn.dataset.copy);
        status.textContent = status.dataset.copied;
      } catch (e) {}
    });
  });
}

// Tombol musik (di header dan di panel Opsi): ikon speaker saat musik nyala, speaker silang saat mati.
function initMusicToggle() {
  const btns = document.querySelectorAll('[data-music-toggle]');
  const paint = () => btns.forEach((btn) => {
    btn.setAttribute('aria-pressed', sound.on);
    btn.querySelectorAll('[data-sound="on"]').forEach((el) => (el.hidden = !sound.on));
    btn.querySelectorAll('[data-sound="off"]').forEach((el) => (el.hidden = sound.on));
  });
  btns.forEach((btn) => btn.addEventListener('click', () => {
    sound.set(!sound.on);
    paint();
  }));
  paint();
}

init();
