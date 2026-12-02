// Test DOM de la page Configuration : diagnostic, tests fournisseurs, aucun secret.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { JSDOM } = require('jsdom');

const rapport = {
  environnement: 'production',
  mode_envoi: 'simulation / manuel',
  secrets_exposes: false,
  resume: { sections_total: 2, sections_pretes: 1, bloquants_total: 1, bloquants_prets: 0, manquants: 2 },
  a_faire_en_priorite: ['YALLAH_PUBLIC_URL', 'RESEND_API_KEY'],
  sections: [
    {
      id: 'securite', titre: 'Accès, comptes et HTTPS', objectif: 'Protéger l’espace privé.',
      niveau: 'bloquant', statut: 'partiel', statut_libelle: 'Partiel', ton: 'warn',
      manquants: ['YALLAH_PUBLIC_URL'],
      items: [
        { cle: 'YALLAH_PUBLIC_URL', libelle: 'URL publique', etat: 'manquant', requis: true, detail: '', aide: 'HTTPS requis.' },
      ],
      etapes: ['Définir YALLAH_PUBLIC_URL.'],
      tests: [], documentation: 'WEB_APP.md', note: '',
    },
    {
      id: 'email', titre: 'Envoi d’emails', objectif: 'Envoyer les messages validés.',
      niveau: 'bloquant', statut: 'a_configurer', statut_libelle: 'À configurer', ton: 'ko',
      manquants: ['fournisseur_email'],
      items: [
        { cle: 'RESEND_API_KEY', libelle: 'Resend — clé API', etat: 'optionnel', requis: false, detail: 'absent', aide: 'Domaine validé.' },
      ],
      etapes: ['Créer une clé Resend.'],
      tests: ['resend'], documentation: 'WEB_APP.md', note: 'Aucun envoi automatique sans fournisseur.',
    },
  ],
};

async function setup() {
  const dom = new JSDOM('<!doctype html><html><body><section id="content"></section></body></html>', {
    url: 'https://app.example.ma', runScripts: 'outside-only',
  });
  const w = dom.window;
  w.data = { token: 'jeton-de-session' };
  w.heading = (eyebrow, title, sub) => `<div class="heading"><div class="eyebrow">${eyebrow}</div><h1>${title}</h1><p class="sub">${sub}</p></div>`;
  const appels = [];
  w.fetch = async (url, options = {}) => {
    appels.push({ url, options });
    if (url === '/api/config/status') return { ok: true, json: async () => rapport };
    if (url === '/api/config/test') {
      return { ok: true, json: async () => ({ connecteur: 'resend', ok: true, message: 'Clé acceptée par Resend — 1 domaine visible.', details: { domaines: 1 } }) };
    }
    return { ok: false, json: async () => ({ error: 'inattendu' }) };
  };
  w.eval(readFileSync('web/config.js', 'utf8'));
  return { dom, w, document: w.document, appels };
}

test('configuration : sections, priorités et absence de secret', async t => {
  const { dom, w, document, appels } = await setup();
  t.after(() => dom.window.close());
  await w.ConfigUI.render();
  assert.equal(appels[0].url, '/api/config/status');
  assert.equal(document.querySelectorAll('.config-card').length, 2);
  assert.match(document.body.textContent, /Tout activer, sans exposer un secret/);
  assert.match(document.body.textContent, /YALLAH_PUBLIC_URL/);
  assert.match(document.body.textContent, /À configurer/);
  assert.match(document.body.textContent, /aucun message/i);
});

test('configuration : test fournisseur sans envoi de message', async t => {
  const { dom, w, document, appels } = await setup();
  t.after(() => dom.window.close());
  await w.ConfigUI.render();
  const bouton = document.querySelector('[data-config-test="resend"]');
  assert(bouton, 'bouton de test Resend attendu');
  bouton.click();
  await new Promise(resolve => setImmediate(resolve));
  const envoi = appels.find(appel => appel.url === '/api/config/test');
  assert(envoi, 'le test doit appeler /api/config/test');
  assert.equal(envoi.options.method, 'POST');
  assert.equal(JSON.parse(envoi.options.body).connecteur, 'resend');
  assert.equal(envoi.options.headers['X-Yallah-Token'], 'jeton-de-session');
  assert.match(document.body.textContent, /Test réussi/);
  assert.match(document.body.textContent, /1 domaine/);
});

test('configuration : page accessible depuis la navigation admin', async t => {
  const dom = new JSDOM(readFileSync('web/index.html', 'utf8'), {
    url: 'https://app.example.ma', runScripts: 'outside-only',
  });
  const w = dom.window;
  const etat = {
    token: 'jeton', user: { role: 'admin' }, records: [], messages: [], annonces: [], events: [],
    matrice: [], segments: [], sources_catalog: {}, site_web: 'https://yallah.example',
    client_followups: {}, daily_quota: { used: 0, max: 15, remaining: 15 }, today: '2026-12-02',
  };
  w.fetch = async url => {
    const contenu = String(url).startsWith('/api/state') ? etat
      : url === '/api/campaigns' ? { campaigns: [], deliveries: [], providers: { email: { ready: false, errors: [] }, whatsapp: { ready: false, errors: [] } }, max_daily: 15, min_interval: 60 }
      : url === '/api/operations' ? {}
      : url === '/api/health' ? { settings: {}, delivery_counts: {}, timezone: 'Africa/Casablanca', emergency_stop: false }
      : url === '/api/config/status' ? rapport
      : {};
    return { ok: true, json: async () => JSON.parse(JSON.stringify(contenu)) };
  };
  w.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
  w.eval(readFileSync('web/operations.js', 'utf8') + '\n' + readFileSync('web/config.js', 'utf8') + '\n' + readFileSync('web/app.js', 'utf8'));
  await new Promise(resolve => setImmediate(resolve));
  const lien = w.document.querySelector('[data-nav="configuration"]');
  assert(lien, 'entrée Configuration attendue pour un administrateur');
  lien.click();
  await new Promise(resolve => setTimeout(resolve, 30));
  assert.equal(w.document.querySelectorAll('.config-card').length, 2);
  assert.match(w.document.body.textContent, /Tout activer, sans exposer un secret/);
  dom.window.close();
});

test('configuration : URL directe /configuration ouvre la page', async t => {
  const dom = new JSDOM(readFileSync('web/index.html', 'utf8'), {
    url: 'https://app.example.ma/configuration', runScripts: 'outside-only',
  });
  const w = dom.window;
  const etat = {
    token: 'jeton', user: { role: 'admin' }, records: [], messages: [], annonces: [], events: [],
    matrice: [], segments: [], sources_catalog: {}, site_web: 'https://yallah.example',
    client_followups: {}, daily_quota: { used: 0, max: 15, remaining: 15 }, today: '2026-12-02',
  };
  w.fetch = async url => {
    const contenu = String(url).startsWith('/api/state') ? etat
      : url === '/api/campaigns' ? { campaigns: [], deliveries: [], providers: { email: { ready: false, errors: [] }, whatsapp: { ready: false, errors: [] } }, max_daily: 15, min_interval: 60 }
      : url === '/api/operations' ? {}
      : url === '/api/health' ? { settings: {}, delivery_counts: {}, timezone: 'Africa/Casablanca', emergency_stop: false }
      : url === '/api/config/status' ? rapport
      : {};
    return { ok: true, json: async () => JSON.parse(JSON.stringify(contenu)) };
  };
  w.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
  w.eval(readFileSync('web/operations.js', 'utf8') + '\n' + readFileSync('web/config.js', 'utf8') + '\n' + readFileSync('web/app.js', 'utf8'));
  await new Promise(resolve => setTimeout(resolve, 50));
  assert.equal(w.document.querySelectorAll('.config-card').length, 2);
  assert.match(w.document.body.textContent, /Tout activer, sans exposer un secret/);
  dom.window.close();
});
