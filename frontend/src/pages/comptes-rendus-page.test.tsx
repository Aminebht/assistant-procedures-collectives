import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ComptesRendusPage } from "./comptes-rendus-page";

describe("ComptesRendusPage", () => {
  afterEach(() => vi.unstubAllGlobals());

  // Attraperait une panne de l'API affichée comme « Aucune réunion ce jour-là ».
  it("dit que les réunions n'ont pas pu être chargées, au lieu d'un jour vide", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ error: "Erreur interne" }), { status: 500 })),
    );
    render(<ComptesRendusPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Les réunions n'ont pas pu être chargées : Erreur interne");
    expect(screen.queryByText("Aucune réunion ce jour-là")).not.toBeInTheDocument();
  });
});
