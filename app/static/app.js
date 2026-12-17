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
  if (window.lucide) lucide.createIcons({ attrs: { 'stroke-width': 1.5 } });
})();
