(() => {
  'use strict';
  const controls = document.getElementById('pf-controls');
  const search = document.getElementById('pf-search');
  const reset = document.getElementById('pf-reset');
  const grid = document.getElementById('pf-grid');
  const count = document.getElementById('pf-count');
  const empty = document.getElementById('pf-empty');
  if (!controls || !search || !reset || !grid || !count || !empty) return;
  const buttons = [...controls.querySelectorAll('button[data-filter]')];
  const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const cards = [...grid.querySelectorAll('.pf-project')].map(node => ({
    node,
    category: node.dataset.category,
    terms: normalize(node.textContent + ' ' + node.dataset.category + ' ' + node.dataset.searchAlias)
  }));
  if (!buttons.length || !cards.length) return;
  let category = 'all';

  function render() {
    const terms = normalize(search.value).split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const card of cards) {
      const matches = (category === 'all' || card.category === category) && terms.every(term => card.terms.includes(term));
      card.node.hidden = !matches;
      if (matches) visible++;
    }
    for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.filter === category));
    const message = visible === 1 ? '1 ficha de proyecto' : visible + ' fichas de proyecto';
    if (count.textContent !== message) count.textContent = message;
    empty.hidden = visible !== 0;
  }

  for (const button of buttons) {
    button.addEventListener('click', () => {
      category = button.dataset.filter;
      render();
    });
  }

  search.addEventListener('input', render);
  reset.addEventListener('click', () => {
    search.value = '';
    category = 'all';
    render();
    search.focus();
  });

  // A direct link to the original remodelaciones anchor must remain useful,
  // even if the user previously hid the San Francisco card.
  window.addEventListener('hashchange', () => {
    if (window.location.hash !== '#remodelaciones') return;
    const target = document.getElementById('remodelaciones');
    if (target && target.hidden) {
      search.value = '';
      category = 'all';
      render();
      target.scrollIntoView();
    }
  });

  render();
  controls.hidden = false;
})();
