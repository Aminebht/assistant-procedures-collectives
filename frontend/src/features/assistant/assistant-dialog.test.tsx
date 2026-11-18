import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AssistantDialog } from "./assistant-dialog";

describe("AssistantDialog", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(
          JSON.stringify([
            { id: "c1", dossier_id: null, created_at: "x", titre: "Quel prix pour Intersport ?", derniere_activite: "2026-11-18T15:28:00Z" },
          ]),
          { status: 200 },
        ),
      ),
    );
  });

  afterEach(() => vi.unstubAllGlobals());

  it("s'ouvre en plein écran avec l'historique toujours visible, et se quitte en haut à gauche", async () => {
    const onOpenChange = vi.fn();
    render(<AssistantDialog dossier={null} open onOpenChange={onOpenChange} />);

    expect(screen.getByRole("complementary", { name: "Historique des conversations" })).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: /Quel prix pour Intersport/ })).toBeInTheDocument();
    expect(screen.getByRole("separator", { name: "Redimensionner l'historique et la conversation" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Quitter l'assistant" }));
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("ferme complètement l'historique et le rouvre depuis la barre du haut", async () => {
    render(<AssistantDialog dossier={null} open onOpenChange={() => {}} />);
    await screen.findByRole("button", { name: /Quel prix pour Intersport/ });

    fireEvent.click(screen.getByRole("button", { name: "Fermer l'historique" }));
    expect(screen.getByRole("complementary", { hidden: true, name: "Historique des conversations" }).parentElement).toHaveClass("hidden");
    expect(screen.queryByRole("separator", { name: "Redimensionner l'historique et la conversation" })).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Historique" }));
    expect(screen.getByRole("complementary", { name: "Historique des conversations" }).parentElement).not.toHaveClass("hidden");
    expect(screen.queryByRole("button", { name: "Historique" })).toBeNull();
  });
});
