// Run from any directory: node --test scripts/test_quote_flow.cjs
// Executes the actual inline form script inside a sandbox with DOM doubles.
// No real browser, network, analytics or WhatsApp requests.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '..', 'cotizacion.html'), 'utf8');
const script = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)]
  .map(m => m[1]).find(s => s.includes("getElementById('quoteForm')"));
assert.ok(script, 'Form script found');

function setup({ analytics = 'normal' } = {}) {
  const calls = [], events = [], controls = {};
  function element(props = {}) {
    const listeners = new Map();
    return { value: '', checked: false, hidden: false, validation: '', reported: 0,
      addEventListener(type, cb) { if (!listeners.has(type)) listeners.set(type, []); listeners.get(type).push(cb); },
      emit(type, event = {}) { for (const cb of listeners.get(type) || []) cb.call(this, event); },
      setCustomValidity(msg) { this.validation = msg; },
      reportValidity() { this.reported++; },
      scrollIntoView() {}, ...props };
  }
  const values = { nombre: 'Persona Ficticia', telefono: '+56000000000', email: 'ficticio@example.invalid',
    ciudad: 'Puerto Montt', tipo: 'Cocina a medida', medidas: '', presupuesto: '', mensaje: 'Prueba sintética: ñ & + #?' };
  for (const [key, value] of Object.entries(values)) controls[key] = element({ value });
  controls.consentimiento = element({ checked: true });
  const required = ['nombre', 'telefono', 'email', 'ciudad', 'tipo', 'mensaje'];
  const form = element({
    querySelectorAll() { return Object.values(controls).filter(c => c !== controls.tipo && c !== controls.presupuesto); },
    checkValidity() { return controls.consentimiento.checked && required.every(k => controls[k].value && !controls[k].validation)
      && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(controls.email.value); }
  });
  const status = element({ hidden: true }), retry = element();
  const doc = { getElementById(id) { return ({ quoteForm: form, whatsappPasoFinal: status, reabrirWhatsapp: retry })[id] || controls[id] || null; } };
  const sandbox = { document: doc, window: { open(...args) { calls.push(args); return null; } } };
  if (analytics !== 'missing') sandbox.gtag = (...args) => {
    if (analytics === 'throw') throw Error('analytics unavailable');
    events.push(JSON.parse(JSON.stringify(args)));
  };
  vm.runInNewContext(script, sandbox, { timeout: 1000 });
  const submit = () => form.emit('submit', { preventDefault() {} });
  const edit = (key, value, event = 'input') => {
    if (key === 'consentimiento') controls[key].checked = value;
    else controls[key].value = value;
    controls[key].emit(event);
    form.emit(event, { target: controls[key] });
  };
  return { calls, events, controls, form, status, retry, submit, edit };
}

test('valid submission and retry: encoded synthetic message, safe flags, no PII in event', () => {
  const x = setup(); x.submit();
  assert.equal(x.calls.length, 1);
  const [url, target, flags] = x.calls[0];
  const u = new URL(url);
  assert.equal(u.origin, 'https://wa.me');
  assert.equal(u.pathname, '/56967797864');
  assert.match(u.searchParams.get('text'), /Prueba sintética: ñ & \+ #\?/);
  assert.match(u.searchParams.get('text'), /ficticio@example.invalid/);
  assert.equal(target, '_blank'); assert.equal(flags, 'noopener,noreferrer');
  assert.deepEqual(x.events, [['event','quote_whatsapp_intent',{form_name:'cotizacion_burdeo',project_type:'Cocina a medida'}]]);
  assert.equal(x.status.hidden, false);
  x.retry.emit('click'); assert.deepEqual(x.calls[1], x.calls[0]); assert.equal(x.events.length, 1);
  assert.match(html, /<button id="reabrirWhatsapp" type="button">/);
  assert.doesNotMatch(html, /reabrirWhatsapp\.href\s*=/);
});

for (const analytics of ['throw', 'missing']) test('contact works with analytics '+analytics, () => {
  const x = setup({analytics}); x.submit(); assert.equal(x.calls.length, 1); assert.equal(x.status.hidden, false);
});

for (const [field,value] of [['nombre',''],['email','incorrecto'],['consentimiento',false],['mensaje','  ']]) {
  test('rejects invalid '+field, () => {
    const x = setup(); x.edit(field,value); x.submit(); assert.equal(x.calls.length,0); assert.equal(x.events.length,0);
    assert.equal(x.status.hidden,true);
  });
}

test('editing after success immediately revokes stale retry, even before submitting again', () => {
  const x = setup(); x.submit(); x.edit('nombre','');
  assert.equal(x.status.hidden,true); x.retry.emit('click'); assert.equal(x.calls.length,1);
  x.submit(); x.retry.emit('click'); assert.equal(x.calls.length,1); assert.equal(x.events.length,1);
});
test('change of project type, optional values, and revoked consent invalidate retry', () => {
  for (const [key,value] of [['tipo','Quincho'],['presupuesto','No definido'],['consentimiento',false]]) {
    const x = setup(); x.submit(); x.edit(key,value,'change');
    assert.equal(x.status.hidden,true); x.retry.emit('click'); assert.equal(x.calls.length,1);
  }
});
test('new valid submission produces only current message', () => {
  const x = setup(); x.submit(); x.edit('mensaje','Proyecto actualizado'); x.submit();
  assert.equal(x.calls.length,2); assert.match(new URL(x.calls[1][0]).searchParams.get('text'), /Proyecto actualizado/);
  assert.doesNotMatch(new URL(x.calls[1][0]).searchParams.get('text'), /Prueba sintética/);
  x.retry.emit('click'); assert.deepEqual(x.calls[2],x.calls[1]);
});
test('form reset invalidates retry', () => {
  const x = setup(); x.submit(); x.form.emit('reset'); assert.equal(x.status.hidden,true);
  x.retry.emit('click'); assert.equal(x.calls.length,1);
});
