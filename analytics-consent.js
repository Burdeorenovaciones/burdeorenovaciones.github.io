/* Burdeo: basic Google Consent Mode. No analytics request before opt-in. */
(() => {
  'use strict';
  const id = 'G-9KVSLHEYNJ';
  const key = 'burdeo.analytics-consent.v1';
  const disable = 'ga-disable-' + id;
  const maxAge = 180 * 24 * 60 * 60 * 1000;
  const denied = {analytics_storage:'denied', ad_storage:'denied',
    ad_user_data:'denied', ad_personalization:'denied'};
  let allowed = false, configured = false, panel, settings, openedFromSettings = false;
  window[disable] = true;
  window.dataLayer = window.dataLayer || [];
  function enqueue(){ window.dataLayer.push(arguments); }
  // Existing contact flow calls gtag; ignore tracking until consent.
  window.gtag = function(){ if (allowed) enqueue.apply(null, arguments); };
  enqueue('consent', 'default', denied);

  function saved() {
    try {
      const record = JSON.parse(localStorage.getItem(key));
      if (record && ['accept','reject'].includes(record.choice) &&
          Number.isFinite(record.time) && record.time <= Date.now() &&
          Date.now() - record.time < maxAge) return record.choice;
    } catch (_) { /* No storage: keep the safe default. */ }
    return null;
  }
  function remember(choice) {
    try { localStorage.setItem(key, JSON.stringify({choice,time:Date.now()})); }
    catch (_) { /* Session still works; ask again on next page. */ }
  }
  function clearAnalyticsCookies() {
    // Remove accessible first-party GA cookies, without touching unrelated cookies.
    const host = location.hostname;
    const domains = ['', host, 'burdeorenovaciones.cl', '.burdeorenovaciones.cl'];
    const paths = ['/'];
    const parts = location.pathname.split('/').filter(Boolean);
    for (let i = 1; i <= parts.length; i++) paths.push('/' + parts.slice(0,i).join('/'));
    try {
      for (const cookie of document.cookie.split(';')) {
        const name = cookie.split('=')[0].trim();
        if (!/^(_ga(?:_[A-Za-z0-9]+)?|_gid|_gat(?:_[A-Za-z0-9_]+)?)$/.test(name)) continue;
        for (const path of paths) for (const domain of domains)
          document.cookie = name + '=; Max-Age=0; path=' + path +
            (domain ? '; domain=' + domain : '') + '; SameSite=Lax';
      }
    } catch (_) { /* Consent still disables collection. */ }
  }
  function apply(choice) {
    if (choice === 'accept') {
      if (allowed) return;
      allowed = true;
      window[disable] = false;
      enqueue('consent', 'update', {...denied, analytics_storage:'granted'});
      if (!configured) {
        configured = true;
        enqueue('js', new Date());
        enqueue('config', id, {allow_google_signals:false, allow_ad_personalization_signals:false});
        const tag = document.createElement('script');
        tag.async = true;
        tag.id = 'burdeo-analytics-tag';
        tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
        document.head.appendChild(tag);
      }
    } else {
      const wasAllowed = allowed;
      allowed = false;
      window[disable] = true;
      if (wasAllowed) enqueue('consent', 'update', denied);
      clearAnalyticsCookies();
    }
  }
  function setChoice(choice) {
    remember(choice);
    apply(choice);
    panel.hidden = true;
    settings.setAttribute('aria-expanded','false');
    if (openedFromSettings) settings.focus();
    openedFromSettings = false;
  }
  function button(label, id) {
    const node = document.createElement('button');
    node.type = 'button';
    node.id = id;
    node.textContent = label;
    return node;
  }
  function render() {
    if (panel) return;
    panel = document.createElement('section');
    panel.id = 'burdeo-consent-panel';
    panel.setAttribute('aria-labelledby','burdeo-consent-title');
    panel.innerHTML = '<div class="burdeo-consent-copy"><h2 id="burdeo-consent-title" tabindex="-1">Tu privacidad</h2>' +
      '<p>Usamos Google Analytics solo si lo aceptas, para entender cómo se usa nuestro sitio y mejorarlo. ' +
      'No usamos estas cookies para publicidad personalizada. Puedes rechazar las cookies de análisis sin afectar la navegación ni las cotizaciones.</p></div>';
    const actions = document.createElement('div');
    actions.className = 'burdeo-consent-actions';
    const accept = button('Aceptar análisis','burdeo-consent-accept');
    const reject = button('Rechazar análisis','burdeo-consent-reject');
    accept.addEventListener('click', () => setChoice('accept'));
    reject.addEventListener('click', () => setChoice('reject'));
    actions.append(accept,reject);
    panel.append(actions);
    const header = document.querySelector('body > header');
    // Compact contact and confirmation pages have centered flex/grid cards.
    // Keep consent and settings inside the card, never as body-level siblings.
    const compact = document.querySelector('body > .link-container, body > main.card');
    if (compact) compact.prepend(panel);
    else if (header) header.after(panel);
    else document.body.prepend(panel);
    const settingsWrap = document.createElement('div');
    settingsWrap.className = 'burdeo-consent-settings';
    settings = button('Preferencias de cookies','burdeo-consent-settings');
    settings.setAttribute('aria-controls',panel.id);
    settings.addEventListener('click', () => {
      openedFromSettings = true;
      panel.hidden = false;
      settings.setAttribute('aria-expanded','true');
      panel.scrollIntoView({block:'center'});
      panel.querySelector('h2').focus({preventScroll:true});
    });
    settingsWrap.append(settings);
    (document.querySelector('footer') || compact || document.body).append(settingsWrap);
    const choice = saved();
    panel.hidden = choice !== null;
    settings.setAttribute('aria-expanded', String(!panel.hidden));
    if (!choice) apply(null);
  }
  apply(saved());
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', render, {once:true});
  else render();

  function syncChoice() {
    const choice = saved();
    apply(choice);
    if (panel) {
      panel.hidden = choice !== null;
      settings.setAttribute('aria-expanded', String(!panel.hidden));
    }
  }
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) syncChoice();
  });
  window.addEventListener('pageshow', event => { if (event.persisted) syncChoice(); });
})();
