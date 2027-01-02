'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const js = fs.readFileSync(path.join(__dirname, '..', 'portfolio.js'), 'utf8');
function fixture() {
  class Element {
    constructor(textContent = '', dataset = {}) {
      this.textContent = textContent; this.dataset = dataset;
      this.hidden = false; this.value = ''; this.attributes = {}; this.events = {};
    }
    addEventListener(event, fn) { this.events[event] = fn; }
    setAttribute(key, value) { this.attributes[key] = value; }
    dispatch(event) { this.events[event]?.(); }
    focus() { this.focused = true; }
    scrollIntoView() { this.scrolled = true; }
  }
  const cards = [
    new Element('Casa Katya Cocina Puerto Varas', {category:'cocinas',searchAlias:''}),
    new Element('San Francisco Remodelación de vivienda Puerto Varas', {category:'remodelaciones',searchAlias:''}),
    new Element('Proyecto Chacana Cocina Los Muermos melamina gris', {category:'cocinas', searchAlias:''}),
    new Element('Valle Volcanes Remodelación de baño Puerto Montt', {category:'banos',searchAlias:''}),
    new Element('Quincho FT Alerce Puerto Montt', {category:'quinchos',searchAlias:''}),
  ];
  const buttons = ['all','cocinas','remodelaciones','banos','quinchos'].map(filter=>new Element('',{filter}));
  const controls = new Element(); controls.hidden = true; controls.querySelectorAll = () => buttons;
  const grid = new Element(); grid.querySelectorAll = () => cards;
  const search = new Element(), reset = new Element(), count = new Element(), empty = new Element();
  const elements = {'pf-controls':controls,'pf-search':search,'pf-reset':reset,'pf-grid':grid,'pf-count':count,'pf-empty':empty,remodelaciones:cards[1]};
  const window = new Element(); window.location = {hash:''};
  vm.runInNewContext(js,{document:{getElementById:id=>elements[id]},window});
  return {cards,buttons,controls,grid,search,reset,count,empty,window,visible:()=>cards.filter(x=>!x.hidden)};
}
test('all cards are visible initially and controls enhance the static page',()=>{
  const f=fixture(); assert.equal(f.controls.hidden,false); assert.equal(f.visible().length,5);
  assert.equal(f.count.textContent,'5 fichas de proyecto'); assert.equal(f.empty.hidden,true);
});
test('category, accent-insensitive multiword search and reset work together',()=>{
  const f=fixture(); f.buttons[1].dispatch('click'); assert.equal(f.visible().length,2);
  f.search.value='VARAS, cocina'; f.search.dispatch('input'); assert.equal(f.visible()[0],f.cards[0]);
  assert.equal(f.count.textContent,'1 ficha de proyecto'); assert.equal(f.buttons[1].attributes['aria-pressed'],'true');
  f.search.value='melamina'; f.search.dispatch('input'); assert.equal(f.visible()[0],f.cards[2]);
  f.search.value='baño'; f.search.dispatch('input'); assert.equal(f.visible().length,0); assert.equal(f.empty.hidden,false);
  f.reset.dispatch('click'); assert.equal(f.visible().length,5); assert.equal(f.search.value,''); assert.equal(f.search.focused,true);
  f.search.value='BANOS'; f.search.dispatch('input'); assert.equal(f.visible()[0],f.cards[3]); assert.equal(f.visible().length,1);
});
test('legacy anchor reveals hidden San Francisco card',()=>{
  const f=fixture(); f.buttons[4].dispatch('click'); assert.equal(f.cards[1].hidden,true);
  f.window.location.hash='#remodelaciones'; f.window.dispatch('hashchange');
  assert.equal(f.cards[1].hidden,false); assert.equal(f.cards[1].scrolled,true);
});
