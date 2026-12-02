/* Page Configuration — diagnostic côté serveur, aucun secret affiché ni demandé. */
(function () {
  'use strict';
  const sanitize = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const tonClass = ton => ton === 'warn' ? 'warn' : ton === 'gray' ? 'gray' : ton === 'ko' ? 'ko' : '';
  const etatIcon = etat => etat === 'ok' ? '✓' : etat === 'optionnel' ? '○' : etat === 'info' ? 'ℹ' : '✗';
  const libelleEtat = etat => ({ok:'configuré', manquant:'manquant', invalide:'à corriger', optionnel:'facultatif', info:'information'}[etat] || etat);

  function resumeCards(report) {
    const r = report.resume || {};
    const mode = report.mode_envoi || 'simulation / manuel';
    return `<div class="stats">
      <div class="stat"><label>Sections prêtes</label><b>${r.sections_pretes ?? 0}/${r.sections_total ?? 0}</b><small>Fonctionnalités configurées</small></div>
      <div class="stat"><label>Blocages levés</label><b>${r.bloquants_prets ?? 0}/${r.bloquants_total ?? 0}</b><small>Accès, email, WhatsApp</small></div>
      <div class="stat"><label>Variables manquantes</label><b>${r.manquants ?? 0}</b><small>À définir côté serveur</small></div>
      <div class="stat"><label>Mode d'envoi</label><b style="font-size:18px;line-height:2.4">${sanitize(mode)}</b><small>YALLAH_ENABLE_LIVE</small></div>
    </div>`;
  }

  function sectionCard(section) {
    const manquants = (section.manquants || []).length;
    const items = (section.items || []).map(item => `<tr>
      <td><code>${sanitize(item.cle)}</code><small>${sanitize(item.libelle)}</small></td>
      <td><span class="config-etat ${item.etat}">${etatIcon(item.etat)} ${sanitize(libelleEtat(item.etat))}</span>${item.requis ? '<small>requis</small>' : ''}</td>
      <td>${sanitize(item.detail || '—')}${item.aide ? `<small>${sanitize(item.aide)}</small>` : ''}</td>
    </tr>`).join('');
    const etapes = (section.etapes || []).length ? `<details><summary>Comment le configurer</summary><ol class="config-steps">${section.etapes.map(e => `<li>${sanitize(e)}</li>`).join('')}</ol></details>` : '';
    const tests = (section.tests || []).length ? `<div class="actions">${section.tests.map(t => `<button type="button" data-config-test="${sanitize(t)}">Tester ${sanitize(t)}</button>`).join('')}</div>` : '';
    return `<div class="card config-card" data-section="${sanitize(section.id)}">
      <div class="card-head">
        <div>
          <h2>${sanitize(section.titre)}</h2>
          <p class="sub">${sanitize(section.objectif)}</p>
        </div>
        <span class="badge ${tonClass(section.ton)}">${sanitize(section.statut_libelle)}</span>
      </div>
      <p class="sub config-niveau">Niveau : <strong>${sanitize(section.niveau)}</strong>${manquants ? ` · <strong>${manquants}</strong> élément(s) requis à compléter` : ''}</p>
      <div class="table-wrap"><table><thead><tr><th>Variable / élément</th><th>État</th><th>Détail</th></tr></thead><tbody>${items}</tbody></table></div>
      ${etapes}
      ${section.note ? `<div class="note">${sanitize(section.note)}</div>` : ''}
      <p class="sub config-doc">Documentation : <code>${sanitize(section.documentation)}</code></p>
      ${tests}
      <div class="config-test-result" role="status" aria-live="polite"></div>
    </div>`;
  }

  async function render() {
    const content = document.querySelector('#content');
    if (!content) return;
    content.innerHTML = heading('CONFIGURATION', 'Tout activer, sans exposer un secret.', 'Diagnostic calculé côté serveur à partir des variables d’environnement. Les valeurs sensibles ne sont jamais renvoyées au navigateur.');
    content.insertAdjacentHTML('beforeend', '<div class="card"><p class="sub">Lecture de la configuration…</p></div>');
    try {
      const response = await fetch('/api/config/status', { headers: { 'Accept': 'application/json' } });
      const report = await response.json();
      if (!response.ok) throw Error(report.error || 'Diagnostic indisponible');
      const prioritaires = report.a_faire_en_priorite || [];
      const prioriteHtml = prioritaires.length
        ? `<div class="note">À compléter en priorité : ${prioritaires.map(v => `<code>${sanitize(v)}</code>`).join(' · ')}</div>`
        : '<div class="note">Tous les éléments requis sont configurés.</div>';
      content.innerHTML = heading('CONFIGURATION', 'Tout activer, sans exposer un secret.', 'Diagnostic calculé côté serveur. Les tests de connexion n’envoient aucun message et ne modifient aucune donnée.')
        + resumeCards(report)
        + `<div class="intro"><span>☰</span><div><h3>Les secrets restent côté serveur</h3><p>Saisissez les variables dans l’environnement de l’hébergeur (Render, Docker, systemd…), jamais dans cette page ni dans Git. « Prêt » signifie que les variables sont présentes, pas que le fournisseur a validé vos accès : lancez les tests. Activez <code>YALLAH_ENABLE_LIVE=1</code> seulement après.</p></div></div>`
        + prioriteHtml
        + `<div class="card"><div class="card-head"><div><h2>Vérifier les fournisseurs</h2><p class="sub">Chaque test ouvre une session ou lit une ressource : aucun email, SMS ou WhatsApp n’est envoyé.</p></div><button type="button" data-config-refresh>↻ Recalculer</button></div></div>`
        + (report.sections || []).map(sectionCard).join('');
    } catch (error) {
      content.innerHTML = heading('CONFIGURATION', 'Diagnostic indisponible.', 'La page nécessite un compte administrateur et un serveur à jour.');
      content.insertAdjacentHTML('beforeend', `<div class="card"><p class="error">${sanitize(error.message)}</p></div>`);
    }
  }

  function showTestResult(button, result) {
    const card = button.closest('.config-card');
    const zone = card ? card.querySelector('.config-test-result') : null;
    if (!zone) return;
    const ok = result && result.ok === true;
    const details = result && result.details && Object.keys(result.details).length
      ? '<small>' + Object.entries(result.details).map(([key, value]) => `${sanitize(key)} : ${sanitize(value)}`).join(' · ') + '</small>'
      : '';
    zone.innerHTML = `<div class="note ${ok ? '' : 'alert-crit'}"><strong>${ok ? '✓ Test réussi' : '✗ Test échoué'}</strong> — ${sanitize(result?.message || 'Réponse vide')}${details}</div>`;
  }

  document.addEventListener('click', async event => {
    const refresh = event.target.closest('[data-config-refresh]');
    if (refresh) return render();
    const button = event.target.closest('[data-config-test]');
    if (!button) return;
    const connecteur = button.dataset.configTest;
    const original = button.textContent;
    button.disabled = true;
    button.textContent = 'Test en cours…';
    try {
      const response = await fetch('/api/config/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Yallah-Token': data.token },
        body: JSON.stringify({ connecteur }),
      });
      const result = await response.json();
      if (!response.ok) throw Error(result.error || 'Test impossible');
      showTestResult(button, result);
    } catch (error) {
      showTestResult(button, { ok: false, message: error.message });
    } finally {
      button.disabled = false;
      button.textContent = original;
    }
  });

  window.ConfigUI = { render };
})();
