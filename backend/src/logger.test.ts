import { Writable } from 'node:stream';
import request from 'supertest';
import { createApp } from './app';
import { createLogger } from './logger';
import { bearer, fakeAi, fakeDb, JWT_SECRET } from './testing/fakes';

function capture() {
  const lines: string[] = [];
  const stream = new Writable({
    write(chunk, _encoding, done) {
      lines.push(String(chunk));
      done();
    },
  });
  return { lines, stream };
}

test('les journaux masquent le jeton, les cookies et le nom d’hôte', async () => {
  const { lines, stream } = capture();
  const app = createApp({
    db: fakeDb().db,
    ai: fakeAi(async () => ({ answer: '', confidence: null, sources: [] })),
    logger: createLogger('info', stream),
    jwtSecret: JWT_SECRET,
    corpusDir: '/tmp',
  });
  const token = bearer();
  await request(app).get('/api/v1/projects').set('authorization', token).set('cookie', 'session=secret-cookie');

  const output = lines.join('');
  expect(output).toContain('[masqué]');
  expect(output).not.toContain(token.slice('Bearer '.length));
  expect(output).not.toContain('secret-cookie');
  expect(lines.map((line) => JSON.parse(line))).not.toContainEqual(expect.objectContaining({ hostname: expect.anything() }));
});
