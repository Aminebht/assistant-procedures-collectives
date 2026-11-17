import { describe, expect, it } from "vitest";
import { startOfWeek, toIsoDate, weekDays, weekLabel } from "./week";

describe("semaine", () => {
  it("commence le lundi", () => {
    expect(toIsoDate(startOfWeek(new Date(2026, 10, 2)))).toBe("2026-11-02");
    expect(toIsoDate(startOfWeek(new Date(2026, 10, 8)))).toBe("2026-11-02");
  });

  it("nomme une semaine à cheval sur deux mois", () => {
    expect(weekLabel(weekDays(new Date(2026, 9, 26)))).toBe("Octobre – Novembre 2026");
    expect(weekLabel(weekDays(new Date(2026, 10, 2)))).toBe("Novembre 2026");
  });
});
