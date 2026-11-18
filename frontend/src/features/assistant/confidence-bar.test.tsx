import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ConfidenceBar } from "./confidence-bar";

describe("ConfidenceBar", () => {
  it("affiche la part des chiffres retrouvés dans les pièces", () => {
    const { container } = render(<ConfidenceBar score={2 / 3} />);
    const bar = screen.getByRole("progressbar");

    expect(bar).toHaveAccessibleName("Chiffres retrouvés dans les pièces citées : 67 %");
    expect(container.textContent).toBe("Chiffres retrouvés dans les pièces citées67 %");
  });

  it("dimensionne la barre sans couleur de jugement", () => {
    const { container } = render(<ConfidenceBar score={0.3} />);
    const indicator = container.querySelector<HTMLElement>("[data-state] > div, [role=progressbar] > div");
    expect(indicator?.style.width).toBe("30%");
    expect(indicator?.className).toContain("bg-slate-500");
    expect(indicator?.className).not.toMatch(/red|green|orange/);
  });
});
