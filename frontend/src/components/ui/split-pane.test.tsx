import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SplitPane } from "./split-pane";

// jsdom n'a pas de PointerEvent : sans lui, clientX n'arrive pas jusqu'au composant.
if (!("PointerEvent" in window)) {
  Object.defineProperty(window, "PointerEvent", { value: MouseEvent });
}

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

  it("masque la gauche sans la démonter : la droite prend toute la place", () => {
    const { rerender } = render(<SplitPane label="R" left={<p>historique</p>} right={<p>conversation</p>} />);
    rerender(<SplitPane label="R" left={<p>historique</p>} right={<p>conversation</p>} leftHidden />);
    expect(screen.queryByRole("separator")).toBeNull();
    expect(screen.getByText("historique").parentElement).toHaveClass("hidden");
    expect(screen.getByText("conversation")).toBeVisible();
  });

  it("se replie quand on tire la barre tout à gauche, ou flèche gauche au minimum", () => {
    const onCollapse = vi.fn();
    render(
      <SplitPane label="R" left={<p>historique</p>} right={<p>conversation</p>} defaultRatio={0.2} min={0.12} onCollapse={onCollapse} />,
    );
    const barre = screen.getByRole("separator");
    const conteneur = barre.parentElement as HTMLElement;
    conteneur.getBoundingClientRect = () => ({ left: 0, width: 1000 }) as DOMRect;

    fireEvent.pointerDown(barre, { pointerId: 1, clientX: 200 });
    fireEvent.pointerMove(barre, { pointerId: 1, clientX: 100 });
    expect(onCollapse).not.toHaveBeenCalled();
    expect(barre).toHaveAttribute("aria-valuenow", "12");

    fireEvent.pointerMove(barre, { pointerId: 1, clientX: 40 });
    expect(onCollapse).toHaveBeenCalledTimes(1);

    fireEvent.keyDown(barre, { key: "ArrowLeft" });
    expect(onCollapse).toHaveBeenCalledTimes(2);
  });
});
