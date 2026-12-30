// Unit simulation: no browser, Google, WhatsApp or external requests.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const {test} = require('node:test');
const source = fs.readFileSync(path.join(__dirname,'../analytics-consent.js'),'utf8');
const KEY = 'burdeo.analytics-consent.v1', ID = 'G-9KVSLHEYNJ';
function setup({choice, raw, broken=false, compactCard=false, cookies='_ga=old; _ga_123=old; unrelated=1'}={}) {
  const nodes = new Map(), scripts=[], writes=[], events={}, storage = new Map();
  if (choice) storage.set(KEY,JSON.stringify({choice,time:Date.now()}));
  if (raw !== undefined) storage.set(KEY,raw);
  function create(tag) {
    let id;
    const node = {tag,hidden:false,children:[],attrs:{},listeners:{},
      set id(v){id=v;nodes.set(v,this)},get id(){return id},
      setAttribute(k,v){this.attrs[k]=v},addEventListener(k,v){this.listeners[k]=v},
      append(...children){this.children.push(...children)},appendChild(child){this.append(child); if (tag==='head') scripts.push(child)},
      prepend(...children){this.children.unshift(...children)},after(...children){this.children.push(...children)},
      querySelector(){return {focus(){}}},scrollIntoView(){},focus(){},
      click(){this.listeners.click?.()}
    };
    return node;
  }
  const compact=compactCard ? create('card') : null;
  const doc={head:create('head'),body:create('body'),readyState:'complete',createElement:create,
    querySelector(selector){return selector==='body > .link-container, body > main.card' ? compact : null},get cookie(){return cookies},set cookie(v){writes.push(v)}};
  const sandbox={document:doc,location:{hostname:'burdeorenovaciones.cl',pathname:'/cocinas/index.html'},
    localStorage:{getItem(k){if(broken)throw Error();return storage.get(k)??null},setItem(k,v){if(broken)throw Error();storage.set(k,v)}},
    addEventListener(k,v){events[k]=v},Date,JSON,Number};
  sandbox.window=sandbox;
  vm.runInNewContext(source,sandbox);
  const q=()=>sandbox.dataLayer.map(x=>Array.from(x));
  return {sandbox,nodes,scripts,writes,events,storage,q,doc,compact,click(id){nodes.get(id).click()}};
}
test('first visit: no tag or analytics events; default all denied',()=>{
  const s=setup();
  assert.equal(s.scripts.length,0);assert.equal(s.sandbox['ga-disable-'+ID],true);
  assert.equal(s.nodes.get('burdeo-consent-panel').hidden,false);
  const q=s.q();assert.equal(q.length,1);assert.deepEqual([q[0][0],q[0][1]],['consent','default']);
  assert.deepEqual(Object.values(q[0][2]),['denied','denied','denied','denied']);
  s.sandbox.gtag('event','quote_whatsapp_intent');assert.equal(s.q().length,1);
});
test('accept only grants analytics and loads exactly one tag; event payload remains available',()=>{
  const s=setup();s.click('burdeo-consent-accept');
  assert.equal(s.scripts.length,1);assert.match(s.scripts[0].src,/googletagmanager\.com\/gtag\/js\?id=G-9KVSLHEYNJ$/);
  const q=s.q();assert.equal(q[1][0],'consent');assert.equal(q[1][1],'update');
  assert.equal(q[1][2].analytics_storage,'granted');
  for (const k of ['ad_storage','ad_user_data','ad_personalization'])assert.equal(q[1][2][k],'denied');
  assert.equal(q[3][0],'config');assert.equal(q[3][1],ID);assert.equal(q[3][2].allow_google_signals,false);
  assert.equal(s.sandbox['ga-disable-'+ID],false);
  s.sandbox.gtag('event','quote_whatsapp_intent',{form_name:'cotizacion_burdeo'});assert.equal(s.q().length,5);
  assert.equal(s.nodes.get('burdeo-consent-panel').hidden,true);
  assert.equal(JSON.parse(s.storage.get(KEY)).choice,'accept');
});
test('reject before opt-in has no tag; remains denied after navigation',()=>{
  const s=setup();s.click('burdeo-consent-reject');assert.equal(s.scripts.length,0);
  assert.equal(s.nodes.get('burdeo-consent-panel').hidden,true);assert.equal(JSON.parse(s.storage.get(KEY)).choice,'reject');
  assert.equal(setup({choice:'reject'}).scripts.length,0);
  assert.ok(s.writes.some(w=>w.startsWith('_ga=')));assert.ok(!s.writes.some(w=>w.startsWith('unrelated=')));
});
test('saved accept loads tag, revoke stops events, reaccept avoids duplicate config',()=>{
  const s=setup({choice:'accept'});assert.equal(s.scripts.length,1);
  s.click('burdeo-consent-settings');assert.equal(s.nodes.get('burdeo-consent-panel').hidden,false);
  s.click('burdeo-consent-reject');assert.equal(s.sandbox['ga-disable-'+ID],true);
  const before=s.q().length;s.sandbox.gtag('event','quote_whatsapp_intent');assert.equal(s.q().length,before);
  assert.equal(s.q().at(-1)[2].analytics_storage,'denied');
  s.click('burdeo-consent-settings');s.click('burdeo-consent-accept');
  assert.equal(s.scripts.length,1);assert.equal(s.q().filter(q=>q[0]==='config').length,1);
});
test('cross-tab denial and invalid stored choice fail closed',()=>{
  const s=setup({choice:'accept'});
  s.storage.set(KEY,JSON.stringify({choice:'reject',time:Date.now()}));s.events.storage({key:KEY});
  assert.equal(s.sandbox['ga-disable-'+ID],true);
  for (const raw of ['junk','{"choice":"accept","time":0}',JSON.stringify({choice:'accept',time:Date.now()+86400000})])
    assert.equal(setup({raw}).scripts.length,0);
  assert.equal(setup({broken:true}).scripts.length,0);
});

test('compact standalone links or confirmation card keeps consent and settings inside',()=>{
  const s=setup({compactCard:true});
  assert.equal(s.doc.body.children.length,0);
  assert.equal(s.compact.children[0],s.nodes.get('burdeo-consent-panel'));
  assert.equal(s.compact.children[1].children[0],s.nodes.get('burdeo-consent-settings'));
  s.click('burdeo-consent-reject');
  assert.equal(s.compact.children[0].hidden,true);
  assert.equal(s.scripts.length,0);
});
