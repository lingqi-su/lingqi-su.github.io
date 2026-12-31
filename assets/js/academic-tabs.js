/* Progressive-enhancement tabs for the publications page.
   Without JS, the tab anchors remain plain in-page links to the
   stacked sections. With JS, they are enhanced into an ARIA tablist. */
(function () {
  'use strict';

  const GRANT = /^#grant-/;

  function init() {
    const tablist = document.querySelector('.pub-tabs');
    const tabs = Array.from(document.querySelectorAll('.pub-tab'));
    if (!tablist || tabs.length === 0) return;

    const panels = tabs.map(tab =>
      document.getElementById((tab.getAttribute('href') || '').slice(1))
    );
    if (panels.some(p => !p)) return;

    const papersTab = tabs[0];
    const projectsTab =
      tabs.find(t => t.hash === '#projects') || tabs[1] || papersTab;

    /* --- ARIA roles, relationships and visual hiding of panel headings --- */
    tablist.setAttribute('role', 'tablist');
    tabs.forEach((tab, i) => {
      const panel = panels[i];
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-controls', panel.id);
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tab.id);
      panel.tabIndex = 0;
      const h2 = panel.querySelector('h2');
      if (h2) h2.hidden = true;
    });

    /* --- selection -------------------------------------------------- */
    function tabFor(hash) {
      const direct = tabs.find(t => t.hash === hash);
      if (direct) return direct;
      if (hash === '#projects' || GRANT.test(hash)) return projectsTab;
      return papersTab; // empty, #papers or unknown hash
    }

    function select(tab) {
      tabs.forEach(t => {
        const on = t === tab;
        t.setAttribute('aria-selected', String(on));
        t.tabIndex = on ? 0 : -1;
      });
      panels.forEach(p => { p.hidden = p !== panels[tabs.indexOf(tab)]; });
    }

    function updateLangLinks(hash) {
      const h = hash === '#projects' || GRANT.test(hash) ? hash : '';
      document.querySelectorAll('.languages a').forEach(a => { a.hash = h; });
    }

    function activate(tab) {
      if (location.hash !== tab.hash) {
        history.pushState(null, '', tab.hash);
      }
      select(tab);
      updateLangLinks(tab.hash);
      tab.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }

    /* --- events ------------------------------------------------------ */
    tablist.addEventListener('click', e => {
      const tab = e.target.closest('.pub-tab');
      if (!tab || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      activate(tab);
    });
    // Keep panels in sync with history and incoming deep links.
    window.addEventListener('hashchange', () => {
      const hash = location.hash;
      select(tabFor(hash));
      updateLangLinks(hash);
      if (hash === '#papers' || hash === '#projects') window.scrollTo(0, 0);
      if (GRANT.test(hash)) document.getElementById(hash.slice(1))?.scrollIntoView();
    });

    tablist.addEventListener('keydown', e => {
      const i = tabs.indexOf(e.target);
      if (i < 0) return;
      let j = -1;
      if (e.key === 'ArrowRight') j = (i + 1) % tabs.length;
      else if (e.key === 'ArrowLeft') j = (i - 1 + tabs.length) % tabs.length;
      else if (e.key === 'Home') j = 0;
      else if (e.key === 'End') j = tabs.length - 1;
      else if (e.key === ' ' || e.key === 'Spacebar') {
        e.preventDefault(); // anchors do not react to Space natively
        activate(tabs[i]);
        return;
      }
      if (j >= 0) {
        e.preventDefault();
        activate(tabs[j]);
      }
    });

    /* --- initial state (no hash is written on first load) ------------- */
    const initialHash = location.hash;
    select(tabFor(initialHash));
    updateLangLinks(initialHash);

    window.addEventListener('load', () => {
      if (location.hash !== initialHash) return;
      if (initialHash === '#papers' || initialHash === '#projects') {
        window.scrollTo(0, 0); // counter native scroll-to-section
      } else if (GRANT.test(initialHash)) {
        const target = document.getElementById(initialHash.slice(1));
        if (target) target.scrollIntoView(); // keep :target, ensure visible
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
