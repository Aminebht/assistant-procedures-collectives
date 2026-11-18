import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PieceViewer } from "./piece-preview";

const PIECE = {
  documentId: "11111111-1111-4111-8111-111111111111",
  nomFichier: "Avenant n° 1 – bail du lot 12 – Valenciennes.pdf",
  pages: [2, 3],
};

describe("PieceViewer", () => {
  let urls: string[];

  beforeEach(() => {
    urls = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        urls.push(url);
        return new Response(new Blob(["%PDF"], { type: "application/pdf" }), { status: 200 });
      }),
    );
    URL.createObjectURL = vi.fn(() => "blob:piece");
    URL.revokeObjectURL = vi.fn();
  });

  afterEach(() => vi.unstubAllGlobals());

  it("ouvre la pièce par l'API, à sa première page citée", async () => {
    render(<PieceViewer piece={PIECE} onClose={() => {}} />);
    const visionneuse = await screen.findByTitle(`${PIECE.nomFichier}, page 2`);
    expect(visionneuse).toHaveAttribute("src", "blob:piece#page=2&navpanes=0&view=FitH");
    expect(urls).toEqual([`/api/v1/documents/${PIECE.documentId}/file`]);
  });

  it("passe d'une page citée à l'autre et se ferme", async () => {
    const onClose = vi.fn();
    render(<PieceViewer piece={PIECE} onClose={onClose} />);
    await screen.findByTitle(`${PIECE.nomFichier}, page 2`);

    fireEvent.click(screen.getByRole("button", { name: "p. 3" }));
    expect(await screen.findByTitle(`${PIECE.nomFichier}, page 3`)).toHaveAttribute("src", "blob:piece#page=3&navpanes=0&view=FitH");

    fireEvent.click(screen.getByRole("button", { name: "Fermer l'aperçu" }));
    expect(onClose).toHaveBeenCalled();
  });
});

describe("PieceViewer, document généré", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        expect(url).toBe("/api/v1/generated-documents/g1/file");
        return new Response("# Fiche de synthèse — Camaïeu\n\n| Débiteur | ACIAM |\n|---|---|", { status: 200 });
      }),
    );
  });

  afterEach(() => vi.unstubAllGlobals());

  it("affiche le Markdown mis en forme, pas en texte brut", async () => {
    render(
      <PieceViewer piece={{ documentId: "g1", nomFichier: "fiche.md", pages: [], genere: true }} onClose={() => {}} />,
    );
    expect(await screen.findByRole("heading", { name: "Fiche de synthèse — Camaïeu" })).toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
  });
});
