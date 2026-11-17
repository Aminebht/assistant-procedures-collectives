import pg, { type QueryResultRow } from 'pg';

/** Accès SQL minimal, injecté dans les routes pour pouvoir le simuler en test. */
export interface Db {
  query<T extends QueryResultRow>(sql: string, params?: unknown[]): Promise<T[]>;
}

export function createDb(connectionString: string): Db & { close(): Promise<void> } {
  const pool = new pg.Pool({ connectionString });
  return {
    async query<T extends QueryResultRow>(sql: string, params: unknown[] = []) {
      const result = await pool.query<T>(sql, params);
      return result.rows;
    },
    close: () => pool.end(),
  };
}
