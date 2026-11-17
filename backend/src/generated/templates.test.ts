import { findTemplate, renderTemplate, TEMPLATES } from './templates';

const fiche = {
  nom: 'Dossier test',
  debiteur: 'Société Test SAS',
  procedure: 'redressement_judiciaire',
  tribunal: 'tribunal de commerce de Test',
  numero_repertoire: '2026-001',
  date_ouverture: '2026-01-15',
};

describe('gabarits', () => {
  it.each(TEMPLATES.map((t) => [t.id]))('remplit tous les champs de %s', (id) => {
    const template = findTemplate(id);
    if (!template) throw new Error('gabarit absent');
    const text = renderTemplate(template, fiche, new Date('2026-11-02T10:00:00Z'));
    expect(text).not.toMatch(/\{\{/);
    expect(text).toContain('Société Test SAS');
  });

  it('écrit la procédure et les dates en français', () => {
    const template = findTemplate('courrier_creancier');
    if (!template) throw new Error('gabarit absent');
    const text = renderTemplate(template, fiche, new Date('2026-11-02T10:00:00Z'));
    expect(text).toContain('redressement judiciaire');
    expect(text).toContain('15/01/2026');
    expect(text).toContain('02/11/2026');
  });

  it('date du jour de Paris, même passé minuit à Paris et pas encore à Greenwich', () => {
    const template = findTemplate('fiche_synthese');
    if (!template) throw new Error('gabarit absent');
    expect(renderTemplate(template, fiche, new Date('2026-11-02T23:30:00Z'))).toContain('Établie le 03/11/2026.');
  });
});
