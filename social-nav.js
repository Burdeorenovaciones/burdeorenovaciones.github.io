(() => {
  const SOCIALS = [
    { name: 'Instagram', url: 'https://www.instagram.com/burdeorenovaciones/', icon: '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.5" cy="6.5" r="1.2" fill="currentColor"/></svg>' },
    { name: 'Facebook', url: 'https://www.facebook.com/burdeorenueva/', icon: '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M14 22v-9h3l.5-4H14V7c0-1 .4-2 2-2h2V2h-3c-4 0-5 2-5 5v2H7v4h3v9z"/></svg>' },
    { name: 'YouTube', url: 'https://www.youtube.com/@BurdeoRenovaciones', icon: '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="2" y="5" width="20" height="14" rx="4" fill="currentColor"/><path d="m10 9 6 3-6 3z" fill="#1a1a1a"/></svg>' },
    { name: 'TikTok', url: 'https://www.tiktok.com/@burdeorenovaciones', icon: '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M14 2h3c.4 3 2 4.5 5 5v3c-2 0-4-.8-5-2v9a6 6 0 1 1-6-6v3a3 3 0 1 0 3 3z"/></svg>' }
  ];

  function makeLinks(className) {
    const box = document.createElement('div');
    box.className = className;
    box.setAttribute('aria-label', 'Redes sociales de Burdeo Renovaciones');
    SOCIALS.forEach(({ name, url, icon }) => {
      const a = document.createElement('a');
      a.href = url;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.setAttribute('aria-label', name + ' de Burdeo Renovaciones');
      a.title = name;
      a.innerHTML = icon;
      box.appendChild(a);
    });
    return box;
  }

  function addStyles() {
    if (document.getElementById('burdeo-social-nav-styles')) return;
    const style = document.createElement('style');
    style.id = 'burdeo-social-nav-styles';
    style.textContent = `
      .burdeo-social-nav{display:flex;align-items:center;gap:7px;flex:0 0 auto;margin-left:24px;padding-left:22px;border-left:1px solid rgba(128,0,32,.18)}
      .burdeo-social-nav + .nav-links,.burdeo-social-nav + .br-nav-links{margin-left:auto!important}
      .burdeo-social-nav a,.burdeo-social-mobile a{width:34px;height:34px;padding:0!important;display:inline-flex;align-items:center;justify-content:center;border-radius:50%;border:1px solid rgba(128,0,32,.22);background:#fff;color:#800020!important;text-decoration:none!important;font-size:14px;line-height:1;transition:background .2s ease,color .2s ease,transform .2s ease,border-color .2s ease,box-shadow .2s ease}
      .burdeo-social-nav svg,.burdeo-social-mobile svg{display:block;width:14px;height:14px;flex:0 0 auto}
      .burdeo-social-nav a:hover,.burdeo-social-nav a:focus-visible,.burdeo-social-mobile a:hover,.burdeo-social-mobile a:focus-visible{background:#800020;color:#fff!important;border-color:#800020;transform:translateY(-2px);box-shadow:0 5px 12px rgba(128,0,32,.16);outline:none}
      .burdeo-social-mobile{display:none}
      .burdeo-social-label{width:100%;margin:2px 0 8px;color:#76706d;font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;text-align:center}
      @media (max-width:1100px) and (min-width:981px){.burdeo-social-nav{gap:5px;margin-left:14px;padding-left:14px}.burdeo-social-nav a{width:29px;height:29px;font-size:12px}.nav-links,.br-nav-links{gap:18px!important}}
      @media (min-width:769px) and (max-width:980px){header .nav-links,header .br-nav-links{display:none!important}header .menu-toggle,header .br-menu-toggle{display:inline-flex!important}header .mobile-menu.open,header .br-mobile-menu.open{display:block!important}}
      @media (max-width:980px){.burdeo-social-nav{display:none!important}.burdeo-social-mobile{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px;margin-top:8px;padding:14px 8px 8px;border-top:1px solid #eee}.burdeo-social-mobile a{width:38px;height:38px;font-size:15px}.burdeo-social-mobile svg{width:15px;height:15px}}
    `;
    document.head.appendChild(style);
  }

  // Agrega un acceso uniforme a Inspiración en las plantillas existentes.
  // Evita duplicados cuando la página ya lo incluye en su HTML.
  function ensureInspirationLink(header) {
    const desktop = header.querySelector('.nav-links, .br-nav-links');
    if (desktop && !desktop.querySelector('a[href="/blog/"]')) {
      const isList = desktop.tagName.toLowerCase() === 'ul';
      const anchor = document.createElement('a');
      anchor.href = '/blog/';
      anchor.textContent = 'Inspiración';
      const node = isList ? document.createElement('li') : anchor;
      if (isList) node.appendChild(anchor);
      const project = Array.from(desktop.querySelectorAll('a')).find(a => a.getAttribute('href')?.includes('proyectos.html'));
      const ref = project ? (isList ? project.closest('li') : project) : null;
      if (ref && ref.parentElement === desktop) desktop.insertBefore(node, ref.nextSibling);
      else desktop.appendChild(node);
    }
    const mobile = header.querySelector('.mobile-menu, .br-mobile-menu');
    if (mobile && !mobile.querySelector('a[href="/blog/"]')) {
      const anchor = document.createElement('a');
      anchor.href = '/blog/';
      anchor.textContent = 'Inspiración';
      const project = Array.from(mobile.querySelectorAll('a')).find(a => a.getAttribute('href')?.includes('proyectos.html'));
      if (project && project.parentElement === mobile) mobile.insertBefore(anchor, project.nextSibling);
      else mobile.appendChild(anchor);
    }
  }

  function init() {
    if (document.querySelector('.burdeo-social-nav')) return;
    const header = document.querySelector('header');
    if (!header) return;
    const nav = header.querySelector('nav') || header.querySelector('.nav-flex') || header.querySelector('.site-nav') || header.querySelector('.br-site-nav');
    if (!nav) return;
    const logo = nav.querySelector('a.logo-img') || nav.querySelector('a.logo-link') || nav.querySelector('a.br-site-logo') || nav.querySelector('a[aria-label*="Burdeo"]') || nav.querySelector('a[aria-label*="Inicio"]');
    if (!logo) return;

    ensureInspirationLink(header);
    addStyles();

    const desktop = makeLinks('burdeo-social-nav');
    logo.insertAdjacentElement('afterend', desktop);

    const mobileMenu = nav.querySelector('.mobile-menu, .br-mobile-menu');
    if (mobileMenu && !mobileMenu.querySelector('.burdeo-social-mobile')) {
      const label = document.createElement('div');
      label.className = 'burdeo-social-label';
      label.textContent = 'Síguenos';
      const mobile = makeLinks('burdeo-social-mobile');
      const cta = mobileMenu.querySelector('.mobile-cta, .br-mobile-cta');
      if (cta) {
        mobileMenu.insertBefore(label, cta);
        mobileMenu.insertBefore(mobile, cta);
      } else {
        mobileMenu.appendChild(label);
        mobileMenu.appendChild(mobile);
      }
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init, { once: true });
  } else {
    init();
  }
})();