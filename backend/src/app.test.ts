import request from 'supertest';
import { createApp } from './app';
import { bearer, ETUDE_A, ETUDE_B, fakeAi, fakeDb, JWT_SECRET, silentLogger } from './testing/fakes';

const DOSSIER = '11111111-1111-4111-8111-111111111111';

function build(respond?: Parameters<typeof fakeDb>[0]) {
  const { db, queries } = fakeDb(respond);
  const ai = fakeAi(async () => ({ answer: 'ok', confidence: 0.5, sources: [] }));
  const app = createApp({ db, ai, logger: silentLogger, jwtSecret: JWT_SECRET, corpusDir: '/tmp' });
  return { app, queries };
}

describe('authentification', () => {
  it('refuse une route protégée sans jeton', async () => {
    const { app } = build();
    await request(app).get('/api/v1/projects').expect(401);
  });

  it('répond 401 quand le mot de passe est faux', async () => {
    const { app } = build(() => []);
    await request(app).post('/api/v1/auth/login').send({ email: 'a@b.test', password: 'x' }).expect(401);
  });

  it('renvoie un jeton quand la base reconnaît le couple', async () => {
    const { app } = build(() => [
      {
        id: '00000000-0000-4000-8000-0000000000a1',
        email: 'a@b.test',
        prenom: 'A',
        nom: 'B',
        etude_id: ETUDE_A,
        etude_nom: 'Étude A',
        etude_slug: 'etude-a',
      },
    ]);
    const res = await request(app).post('/api/v1/auth/login').send({ email: 'a@b.test', password: 'x' }).expect(200);
    expect(res.body.token).toEqual(expect.any(String));
    expect(res.body.user.etude).toEqual({ id: ETUDE_A, nom: 'Étude A', slug: 'etude-a' });
  });

  it('valide le corps de la connexion', async () => {
    const { app } = build();
    await request(app).post('/api/v1/auth/login').send({ email: 'pas-un-email' }).expect(400);
  });
});

describe('cloisonnement par étude', () => {
  it('filtre la liste des dossiers sur l’étude du jeton', async () => {
    const { app, queries } = build(() => []);
    await request(app).get('/api/v1/projects').set('authorization', bearer(ETUDE_B)).expect(200);
    expect(queries[0]?.params[0]).toBe(ETUDE_B);
  });

  it('répond 404 pour un dossier d’une autre étude', async () => {
    const { app, queries } = build(() => []);
    await request(app).get(`/api/v1/documents/project/${DOSSIER}`).set('authorization', bearer(ETUDE_A)).expect(404);
    expect(queries[0]?.params).toEqual([DOSSIER, ETUDE_A]);
  });

  it('cloisonne le téléchargement d’une pièce', async () => {
    const { app, queries } = build(() => []);
    await request(app).get(`/api/v1/documents/${DOSSIER}/file`).set('authorization', bearer(ETUDE_B)).expect(404);
    expect(queries[0]?.sql).toMatch(/d\.etude_id = \$2/);
    expect(queries[0]?.params).toEqual([DOSSIER, ETUDE_B]);
  });
});

describe('réunions', () => {
  it('refuse une fin antérieure au début', async () => {
    const { app } = build();
    await request(app)
      .post('/api/v1/meetings')
      .set('authorization', bearer())
      .send({ sujet: 'Point', date: '2026-11-03', debut: '10:00', fin: '09:00' })
      .expect(400);
  });

  it('exige des bornes de date', async () => {
    const { app } = build();
    await request(app).get('/api/v1/meetings').set('authorization', bearer()).expect(400);
  });
});

describe('cloisonnement de chaque route à identifiant', () => {
  // La base simulée ne renvoie rien : l'objet n'est pas dans l'étude du jeton. Chaque route doit
  // répondre 404 (jamais 403, jamais 200) et avoir passé l'étude du jeton à sa première requête.
  const routes: [string, (app: ReturnType<typeof build>['app']) => request.Test][] = [
    ['GET /projects/:id', (app) => request(app).get(`/api/v1/projects/${DOSSIER}`)],
    ['GET /folders/project/:id', (app) => request(app).get(`/api/v1/folders/project/${DOSSIER}`)],
    ['GET /documents/project/:id', (app) => request(app).get(`/api/v1/documents/project/${DOSSIER}`)],
    ['GET /documents/:id/file', (app) => request(app).get(`/api/v1/documents/${DOSSIER}/file`)],
    ['GET /generated-documents/project/:id', (app) => request(app).get(`/api/v1/generated-documents/project/${DOSSIER}`)],
    ['GET /generated-documents/:id/file', (app) => request(app).get(`/api/v1/generated-documents/${DOSSIER}/file`)],
    [
      'POST /generated-documents',
      (app) => request(app).post('/api/v1/generated-documents').send({ project_id: DOSSIER, gabarit: 'fiche_synthese' }),
    ],
    [
      'POST /meetings (dossier)',
      (app) =>
        request(app)
          .post('/api/v1/meetings')
          .send({ sujet: 'Point', date: '2026-11-03', debut: '09:00', fin: '10:00', dossier_id: DOSSIER }),
    ],
    ['PUT /chats', (app) => request(app).put('/api/v1/chats').send({ dossier_id: DOSSIER })],
    ['POST /chats/:id/messages', (app) => request(app).post(`/api/v1/chats/${DOSSIER}/messages`).send({ content: 'Q' })],
    ['GET /chats/:id/messages', (app) => request(app).get(`/api/v1/chats/${DOSSIER}/messages`)],
  ];

  it.each(routes)('%s répond 404 hors de l’étude', async (_label, call) => {
    const { app, queries } = build(() => []);
    await call(app).set('authorization', bearer(ETUDE_B)).expect(404);
    expect(queries[0]?.params).toContain(ETUDE_B);
    expect(queries[0]?.params).toContain(DOSSIER);
    expect(queries.some((q) => /^\s*(insert|update)/i.test(q.sql))).toBe(false);
  });
});

describe('erreurs de requête', () => {
  it('répond 400, pas 500, à un JSON malformé', async () => {
    const { app } = build();
    const res = await request(app)
      .post('/api/v1/auth/login')
      .set('content-type', 'application/json')
      .send('{"email":')
      .expect(400);
    expect(res.body).toEqual({ error: 'Corps JSON malformé' });
  });

  it('répond 404 en JSON sur une route inconnue', async () => {
    const { app } = build();
    const res = await request(app).get('/api/v1/inconnue').set('authorization', bearer()).expect(404);
    expect(res.body).toEqual({ error: 'Route introuvable' });
  });

  it('refuse une date qui n’existe pas avant d’interroger la base', async () => {
    const { app, queries } = build();
    await request(app).get('/api/v1/meetings?from=2026-02-30&to=2026-03-01').set('authorization', bearer()).expect(400);
    await request(app).get('/api/v1/meetings?from=2026-13-45&to=2026-03-01').set('authorization', bearer()).expect(400);
    expect(queries).toHaveLength(0);
  });
});
