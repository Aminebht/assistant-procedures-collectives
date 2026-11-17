import pino from 'pino';

/**
 * Les journaux ne gardent ni le jeton de session, ni les cookies, ni le nom d'hôte du poste :
 * ils doivent pouvoir être lus, collés ou partagés sans rien exposer.
 */
export const REDACTED_PATHS = ['req.headers.authorization', 'req.headers.cookie', 'res.headers["set-cookie"]'];

export function createLogger(level: string, destination?: pino.DestinationStream) {
  const options: pino.LoggerOptions = {
    level,
    base: null,
    redact: { paths: REDACTED_PATHS, censor: '[masqué]' },
  };
  if (destination) return pino(options, destination);
  return pino({
    ...options,
    transport: process.stdout.isTTY ? { target: 'pino-pretty', options: { colorize: true } } : undefined,
  });
}

export type Logger = ReturnType<typeof createLogger>;
