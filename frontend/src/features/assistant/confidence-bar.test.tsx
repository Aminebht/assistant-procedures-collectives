import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ConfidenceBar } from "./confidence-bar";

describe("ConfidenceBar", () => {
  it("expose la valeur en ARIA sans l'afficher", () => {
    const { container } = render(<ConfidenceBar score={0.95} />);
    const bar = screen.getByRole("progressbar");

    expect(bar).toHaveAttribute("aria-valuenow", "0.95");
    expect(bar).toHaveAttribute("aria-valuemax", "1");
    expect(bar).toHaveAccessibleName("Indice de confiance : 0,95 sur 1 — Élevée");
    expect(container.textContent).toBe("Indice de confiance");
    expect(container.textContent).not.toMatch(/\d/);
  });

  it("dimensionne la barre selon le score", () => {
    const { container } = render(<ConfidenceBar score={0.3} />);
    const indicator = container.querySelector<HTMLElement>("[data-state] > div, [role=progressbar] > div");
    expect(indicator?.style.width).toBe("30%");
    expect(indicator?.className).toContain("bg-red-500");
  });
});
