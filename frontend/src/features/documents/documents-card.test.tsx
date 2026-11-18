import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DocumentsCard } from "./documents-card";

const PIECE = {
  id: "11111111-1111-4111-8111-111111111111",
  folder_id: null,
  nom_fichier: "Bail commercial – lot 3 – Lille.pdf",
  type_piece: "bail",
  pages: 2,
  taille_octets: 12000,
  created_at: "2026-11-02T10:00:00Z",
};
const GENERE = { id: "g1", gabarit: "fiche_synthese", nom_fichier: "fiche.md", created_at: "2026-11-02T10:00:00Z" };

describe("DocumentsCard", () => {
  let urls: string[];

  beforeEach(() => {
    urls = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        urls.push(url);
        return url.includes("generated")
          ? new Response("# Fiche de synthèse", { status: 200 })
          : new Response(new Blob(["%PDF"], { type: "application/pdf" }), { status: 200 });
      }),
    );
    URL.createObjectURL = vi.fn(() => "blob:piece");
    URL.revokeObjectURL = vi.fn();
  });

  afterEach(() => vi.unstubAllGlobals());

  it("ouvre une pièce en aperçu d'un clic sur son nom", async () => {
    render(<DocumentsCard folders={[]} documents={[PIECE]} generated={[GENERE]} />);
    fireEvent.click(screen.getByRole("button", { name: `Aperçu de ${PIECE.nom_fichier}` }));
    expect(await screen.findByTitle(`${PIECE.nom_fichier}, page 1`)).toHaveAttribute("src", "blob:piece#page=1&navpanes=0&view=FitH");
    expect(urls).toEqual([`/api/v1/documents/${PIECE.id}/file`]);
  });

  it("ouvre un document généré mis en forme", async () => {
    render(<DocumentsCard folders={[]} documents={[PIECE]} generated={[GENERE]} />);
    fireEvent.click(screen.getByRole("radio", { name: /Générés/ }));
    fireEvent.click(screen.getByRole("button", { name: "Aperçu de fiche.md" }));
    expect(await screen.findByRole("heading", { name: "Fiche de synthèse" })).toBeInTheDocument();
    expect(urls).toEqual(["/api/v1/generated-documents/g1/file"]);
  });
});
