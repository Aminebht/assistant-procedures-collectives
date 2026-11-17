import jwt from 'jsonwebtoken';
import { z } from 'zod';

export const sessionSchema = z.object({
  sub: z.string().uuid(),
  etude_id: z.string().uuid(),
});

export type Session = z.infer<typeof sessionSchema>;

export function signSession(session: Session, secret: string): string {
  return jwt.sign(session, secret, { expiresIn: '12h' });
}

export function verifySession(token: string, secret: string): Session | null {
  try {
    return sessionSchema.parse(jwt.verify(token, secret));
  } catch {
    return null;
  }
}
