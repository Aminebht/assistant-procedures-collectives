import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SplitPane } from "./split-pane";

describe("SplitPane", () => {
  it("sans panneau de droite, pas de barre : la gauche prend toute la place", () => {
    render(<SplitPane label="Redimensionner" left={<p>conversation</p>} />);
    expect(screen.queryByRole("separator")).toBeNull();
    expect(screen.getByText("conversation")).toBeInTheDocument();
  });

  it("se redimensionne au clavier, dans ses bornes, et revient au milieu au double clic", () => {
    render(<SplitPane label="Redimensionner" left={<p>gauche</p>} right={<p>droite</p>} defaultRatio={0.5} />);
    const barre = screen.getByRole("separator", { name: "Redimensionner" });
    expect(barre).toHaveAttribute("aria-valuenow", "50");

    fireEvent.keyDown(barre, { key: "ArrowRight" });
    expect(barre).toHaveAttribute("aria-valuenow", "55");

    for (let i = 0; i < 20; i += 1) fireEvent.keyDown(barre, { key: "ArrowLeft" });
    expect(barre).toHaveAttribute("aria-valuenow", "25");

    fireEvent.doubleClick(barre);
    expect(barre).toHaveAttribute("aria-valuenow", "50");
  });
});
