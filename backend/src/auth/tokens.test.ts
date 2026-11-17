import { signSession, verifySession } from './tokens';

const SECRET = 'test-secret-at-least-16-chars';
const session = {
  sub: '00000000-0000-4000-8000-0000000000a1',
  etude_id: '00000000-0000-4000-8000-00000000000a',
};

describe('jetons de session', () => {
  it('relit une session signée', () => {
    expect(verifySession(signSession(session, SECRET), SECRET)).toEqual(session);
  });

  it('refuse un jeton signé avec un autre secret', () => {
    expect(verifySession(signSession(session, SECRET), 'un-autre-secret-de-16-car')).toBeNull();
  });

  it('refuse un jeton malformé', () => {
    expect(verifySession('pas-un-jeton', SECRET)).toBeNull();
  });
});
