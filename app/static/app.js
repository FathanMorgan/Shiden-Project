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
