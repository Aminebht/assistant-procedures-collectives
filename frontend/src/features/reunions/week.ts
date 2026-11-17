/** Outils de semaine en dates locales (AAAA-MM-JJ), lundi en premier. */

export function toIsoDate(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function startOfWeek(date: Date): Date {
  const start = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  const offset = (start.getDay() + 6) % 7;
  start.setDate(start.getDate() - offset);
  return start;
}

export function addDays(date: Date, days: number): Date {
  const next = new Date(date);
  next.setDate(next.getDate() + days);
  return next;
}

export function weekDays(start: Date): Date[] {
  return Array.from({ length: 7 }, (_, i) => addDays(start, i));
}

const monthFormat = new Intl.DateTimeFormat("fr-FR", { month: "long" });

export function weekLabel(days: Date[]): string {
  const first = days[0]!;
  const last = days[days.length - 1]!;
  const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
  const year = last.getFullYear();
  if (first.getMonth() === last.getMonth()) return `${cap(monthFormat.format(first))} ${year}`;
  return `${cap(monthFormat.format(first))} – ${cap(monthFormat.format(last))} ${year}`;
}
