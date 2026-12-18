const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const projects = ['proyecto-katya.html', 'proyecto-william.html', 'proyecto-luigi.html'];

for (const project of projects) {
  test(project + ': original in modal; alt and navigation preserved', () => {
    const html = fs.readFileSync(path.join(root, 'cocinas', project), 'utf8');
    const section = html.match(/<section class="gallery-grid">([\s\S]*?)<\/section>/);
    assert.ok(section, 'gallery section exists');
    const base = new URL('https://burdeorenovaciones.cl/cocinas/' + project);
    function absolute(value) { return new URL(value, base).href; }
    const images = Array.from(section[1].matchAll(/<img\b[^>]*>/gi)).map(([tag]) => {
      const get = name => tag.match(new RegExp('\\s' + name + '="([^"]*)"'))?.[1];
      return {src: absolute(get('src')), alt: get('alt'), dataset: {fullSrc: get('data-full-src')}};
    });
    assert.ok(images.length > 1);
    assert.ok(images.some(x => x.dataset.fullSrc));
    const script = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].find(m => m[1].includes('const galleryImages'));
    assert.ok(script);
    const modal = {style: {}};
    const modalImg = {alt: '', set src(value) { this.resolvedSrc = absolute(value); }};
    const close = {}, prev = {}, next = {};
    const document = {
      getElementById(id) { return {'imageModal': modal, 'modalImg': modalImg}[id]; },
      querySelector(selector) { return {'#imageModal .close': close, '.modal-prev': prev, '.modal-next': next}[selector]; },
      querySelectorAll(selector) { assert.equal(selector, '.gallery-grid img'); return images; }
    };
    vm.runInNewContext(script[1], {document});
    function check(i) {
      assert.equal(modalImg.resolvedSrc, absolute(images[i].dataset.fullSrc || images[i].src));
      assert.equal(modalImg.alt, images[i].alt);
      assert.equal(modal.style.display, 'flex');
    }
    images.forEach((img,i) => {
      img.onclick(); check(i);
      if (img.dataset.fullSrc) assert.notEqual(modalImg.resolvedSrc, img.src);
    });
    next.onclick(); check(0);
    prev.onclick(); check(images.length-1);
    close.onclick(); assert.equal(modal.style.display, 'none');
    images[0].onclick(); modal.onclick({target: modal}); assert.equal(modal.style.display, 'none');
  });
}
