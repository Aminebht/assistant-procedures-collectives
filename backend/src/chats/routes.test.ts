import pino from 'pino';
import request from 'supertest';
import { createApp } from '../app';
import { bearer, ETUDE_A, fakeAi, fakeDb, JWT_SECRET, silentLogger, USER_A } from '../testing/fakes';
import { AiQuotaError, createAiClient, type AiClient } from './aiClient';
import { ERROR_MESSAGE, INTERRUPTED_MESSAGE, QUOTA_MESSAGE } from './routes';

const DOSSIER = '11111111-1111-4111-8111-111111111111';
const CHAT = '22222222-2222-4222-8222-222222222222';
const ASSISTANT_MSG = '33333333-3333-4333-8333-333333333333';

const flush = () => new Promise((resolve) => setImmediate(resolve));

function build(ai: AiClient, failUpdates = false, logger = silentLogger) {
  const { db, queries } = fakeDb((sql) => {
    if (failUpdates && sql.startsWith('update messages')) throw new Error('connexion perdue');
    if (sql.startsWith('select id, dossier_id from chats')) return [{ id: CHAT, dossier_id: DOSSIER }];
    if (sql.startsWith('with question as')) {
      return [
        { id: 'u', role: 'user', status: 'done' },
        { id: ASSISTANT_MSG, role: 'assistant', status: 'pending' },
      ];
    }
    if (sql.startsWith('select 1 from dossiers')) return [{}];
    if (sql.startsWith('insert into chats')) return [{ id: CHAT, dossier_id: DOSSIER }];
    return [];
  });
  const app = createApp({ db, ai, logger, jwtSecret: JWT_SECRET, corpusDir: '/tmp', aiTimeoutMs: 240_000 });
  return { app, queries };
}

describe('flux du chatbot', () => {
  it('crée la conversation dans l’étude de l’utilisateur', async () => {
    const { app, queries } = build(fakeAi(async () => ({ answer: '', confidence: null, sources: [] })));
    await request(app).put('/api/v1/chats').set('authorization', bearer()).send({ dossier_id: DOSSIER }).expect(201);
    const insert = queries.find((q) => q.sql.startsWith('insert into chats'));
    expect(insert?.params).toEqual([ETUDE_A, USER_A, DOSSIER]);
  });

  it('crée une conversation sur tout le portefeuille quand aucun dossier n’est donné', async () => {
    for (const body of [{}, { dossier_id: null }]) {
      const { app, queries } = build(fakeAi(async () => ({ answer: '', confidence: null, sources: [] })));
      await request(app).put('/api/v1/chats').set('authorization', bearer()).send(body).expect(201);
      expect(queries.some((q) => q.sql.startsWith('select 1 from dossiers'))).toBe(false);
      const insert = queries.find((q) => q.sql.startsWith('insert into chats'));
      expect(insert?.params).toEqual([ETUDE_A, USER_A, null]);
    }
  });

  it('refuse un dossier_id qui n’est pas un uuid', async () => {
    const { app } = build(fakeAi(async () => ({ answer: '', confidence: null, sources: [] })));
    await request(app).put('/api/v1/chats').set('authorization', bearer()).send({ dossier_id: '' }).expect(400);
  });

  it('répond 404 pour un dossier d’une autre étude', async () => {
    const { db } = fakeDb(() => []);
    const app = createApp({
      db,
      ai: fakeAi(async () => ({ answer: '', confidence: null, sources: [] })),
      logger: silentLogger,
      jwtSecret: JWT_SECRET,
      corpusDir: '/tmp',
      aiTimeoutMs: 240_000,
    });
    await request(app).put('/api/v1/chats').set('authorization', bearer()).send({ dossier_id: DOSSIER }).expect(404);
  });

  it('transmet un dossier null à l’IA pour une conversation de portefeuille', async () => {
    const answer = jest.fn<ReturnType<AiClient['answer']>, Parameters<AiClient['answer']>>(async () => ({
      answer: 'Réponse',
      confidence: null,
      sources: [],
    }));
    const { db } = fakeDb((sql) => {
      if (sql.startsWith('select id, dossier_id from chats')) return [{ id: CHAT, dossier_id: null }];
      if (sql.startsWith('with question as')) {
        return [
          { id: 'u', role: 'user', status: 'done' },
          { id: ASSISTANT_MSG, role: 'assistant', status: 'pending' },
        ];
      }
      return [];
    });
    const app = createApp({ db, ai: fakeAi(answer), logger: silentLogger, jwtSecret: JWT_SECRET, corpusDir: '/tmp', aiTimeoutMs: 240_000 });
    await request(app)
      .post(`/api/v1/chats/${CHAT}/messages`)
      .set('authorization', bearer())
      .send({ content: 'Quel prix pour Intersport ?' })
      .expect(201);
    await flush();
    expect(answer).toHaveBeenCalledWith({ question: 'Quel prix pour Intersport ?', etude_id: ETUDE_A, dossier_id: null });
  });

  it('liste les conversations d’un dossier pour l’utilisateur seul, dans son étude', async () => {
    const { db, queries } = fakeDb((sql) => {
      if (sql.startsWith('select 1 from dossiers')) return [{}];
      if (sql.includes('from chats c')) return [{ id: CHAT, dossier_id: DOSSIER, titre: 'Quel est le passif ?' }];
      return [];
    });
    const app = createApp({ db, ai: fakeAi(async () => ({ answer: '', confidence: null, sources: [] })), logger: silentLogger, jwtSecret: JWT_SECRET, corpusDir: '/tmp', aiTimeoutMs: 240_000 });
    const res = await request(app).get(`/api/v1/chats?dossier_id=${DOSSIER}`).set('authorization', bearer()).expect(200);
    expect(res.body).toEqual([{ id: CHAT, dossier_id: DOSSIER, titre: 'Quel est le passif ?' }]);
    const liste = queries.find((q) => q.sql.includes('from chats c'));
    expect(liste?.params).toEqual([ETUDE_A, USER_A, DOSSIER, 50]);
  });

  it('liste les conversations de portefeuille sans dossier_id', async () => {
    const { db, queries } = fakeDb(() => []);
    const app = createApp({ db, ai: fakeAi(async () => ({ answer: '', confidence: null, sources: [] })), logger: silentLogger, jwtSecret: JWT_SECRET, corpusDir: '/tmp', aiTimeoutMs: 240_000 });
    await request(app).get('/api/v1/chats').set('authorization', bearer()).expect(200);
    expect(queries.some((q) => q.sql.startsWith('select 1 from dossiers'))).toBe(false);
    expect(queries.find((q) => q.sql.includes('from chats c'))?.params).toEqual([ETUDE_A, USER_A, null, 50]);
  });

  it('répond 404 pour l’historique d’un dossier d’une autre étude', async () => {
    const { db } = fakeDb(() => []);
    const app = createApp({ db, ai: fakeAi(async () => ({ answer: '', confidence: null, sources: [] })), logger: silentLogger, jwtSecret: JWT_SECRET, corpusDir: '/tmp', aiTimeoutMs: 240_000 });
    await request(app).get(`/api/v1/chats?dossier_id=${DOSSIER}`).set('authorization', bearer()).expect(404);
  });

  it('répond 201 tout de suite puis enregistre la réponse de l’IA', async () => {
    const answer = jest.fn<ReturnType<AiClient['answer']>, Parameters<AiClient['answer']>>(async () => ({
      answer: 'Réponse',
      confidence: 0.42,
      sources: [{ document_id: DOSSIER, nom_fichier: 'a.pdf', pages: [1] }],
    }));
    const { app, queries } = build(fakeAi(answer));
    const res = await request(app)
      .post(`/api/v1/chats/${CHAT}/messages`)
      .set('authorization', bearer())
      .send({ content: 'Quel est le passif ?' })
      .expect(201);
    expect(res.body.assistant_message.status).toBe('pending');
    await flush();
    expect(answer).toHaveBeenCalledWith({ question: 'Quel est le passif ?', etude_id: ETUDE_A, dossier_id: DOSSIER });
    const update = queries.find((q) => q.sql.includes("status = 'done'"));
    expect(update?.params).toEqual([ASSISTANT_MSG, 'Réponse', 0.42, expect.stringContaining('a.pdf'), null]);
  });

  it('enregistre les affirmations quand un second LLM a vérifié la réponse', async () => {
    const verification = {
      affirmations: [{ texte: '41 salariés repris', renvois: [1], verdict: 'confirmee' as const, explication: '' }],
      appuyees: 1,
      total: 1,
      modele: 'gemini-3.5-flash-lite',
    };
    const { app, queries } = build(
      fakeAi(async () => ({
        answer: 'Réponse [1]',
        confidence: 1,
        sources: [{ document_id: DOSSIER, nom_fichier: 'a.pdf', pages: [1] }],
        verification,
      })),
    );
    await request(app).post(`/api/v1/chats/${CHAT}/messages`).set('authorization', bearer()).send({ content: 'Q ?' }).expect(201);
    await flush();
    const update = queries.find((q) => q.sql.includes("status = 'done'"));
    expect(JSON.parse(update?.params?.[4] as string)).toEqual(verification);
  });

  it('marque le message en erreur quand l’IA échoue', async () => {
    const { app, queries } = build(
      fakeAi(async () => {
        throw new Error('panne');
      }),
    );
    await request(app)
      .post(`/api/v1/chats/${CHAT}/messages`)
      .set('authorization', bearer())
      .send({ content: 'Question' })
      .expect(201);
    await flush();
    await flush();
    const update = queries.find((q) => q.sql.includes("status = 'error'"));
    expect(update?.params).toEqual([ASSISTANT_MSG, ERROR_MESSAGE]);
  });

  it('dit « quota du fournisseur atteint » quand l’IA manque de quota', async () => {
    const { app, queries } = build(
      fakeAi(async () => {
        throw new AiQuotaError('429');
      }),
    );
    await request(app)
      .post(`/api/v1/chats/${CHAT}/messages`)
      .set('authorization', bearer())
      .send({ content: 'Question' })
      .expect(201);
    await flush();
    await flush();
    const update = queries.find((q) => q.sql.includes("status = 'error'"));
    expect(update?.params).toEqual([ASSISTANT_MSG, QUOTA_MESSAGE]);
  });
});

describe('flux du chatbot : pannes et lecture', () => {
  it('n’arrête pas le processus quand la base refuse de marquer l’erreur', async () => {
    const lines: string[] = [];
    const logger = pino({ level: 'error' }, { write: (line: string) => void lines.push(line) });
    const { app, queries } = build(
      fakeAi(async () => {
        throw new Error('panne');
      }),
      true,
      logger,
    );
    // Sans le second try/catch, la promesse lancée sans `await` rejette : Node s'arrête.
    const unhandled = jest.fn();
    process.on('unhandledRejection', unhandled);
    try {
      await request(app).post(`/api/v1/chats/${CHAT}/messages`).set('authorization', bearer()).send({ content: 'Q' }).expect(201);
      await flush();
      await flush();
      await flush();
    } finally {
      process.off('unhandledRejection', unhandled);
    }
    expect(unhandled).not.toHaveBeenCalled();
    expect(queries.filter((q) => q.sql.includes("status = 'error'"))).toHaveLength(1);
    expect(lines.join('')).toContain('non marqué en erreur');
  });

  it('enregistre la question et la réponse en attente en une seule instruction', async () => {
    const { app, queries } = build(fakeAi(async () => ({ answer: '', confidence: null, sources: [] })));
    const res = await request(app)
      .post(`/api/v1/chats/${CHAT}/messages`)
      .set('authorization', bearer())
      .send({ content: '  Question  ' })
      .expect(201);
    expect(res.body.user_message.role).toBe('user');
    expect(res.body.assistant_message.id).toBe(ASSISTANT_MSG);
    const inserts = queries.filter((q) => q.sql.includes('insert into messages'));
    expect(inserts).toHaveLength(1);
    expect(inserts[0]?.params).toEqual([CHAT, 'Question']);
  });

  it('passe en erreur une réponse restée en attente au-delà du délai de l’IA, puis lit dans l’ordre', async () => {
    const { app, queries } = build(fakeAi(async () => ({ answer: '', confidence: null, sources: [] })));
    await request(app).get(`/api/v1/chats/${CHAT}/messages`).set('authorization', bearer()).expect(200);
    const stale = queries.find((q) => q.sql.startsWith('update messages'));
    expect(stale?.sql).toMatch(/status = 'pending'/);
    expect(stale?.params).toEqual([CHAT, INTERRUPTED_MESSAGE, 300]);
    const read = queries.at(-1);
    // `role` croissant : 'user' avant 'assistant' (ordre de l'énumération), jamais `desc`.
    expect(read?.sql).toMatch(/order by created_at, role$/);
  });

  it('ne réécrit pas une réponse déjà passée en erreur', async () => {
    const { app, queries } = build(fakeAi(async () => ({ answer: 'Tard', confidence: 0.1, sources: [] })));
    await request(app).post(`/api/v1/chats/${CHAT}/messages`).set('authorization', bearer()).send({ content: 'Q' });
    await flush();
    const done = queries.find((q) => q.sql.includes("status = 'done'"));
    expect(done?.sql).toMatch(/where id = \$1 and status = 'pending'/);
  });
});

describe('client de l’IA', () => {
  afterEach(() => jest.restoreAllMocks());

  it('traduit un 429 de l’ai-backend en AiQuotaError', async () => {
    jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{"code":"quota"}', { status: 429 }));
    const client = createAiClient('http://localhost:1', 'jeton-interne');
    await expect(client.answer({ question: 'q', etude_id: ETUDE_A, dossier_id: DOSSIER })).rejects.toBeInstanceOf(
      AiQuotaError,
    );
  });
});
