import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { SourcesList } from "./sources-list";

const SOURCE = {
  document_id: "11111111-1111-4111-8111-111111111111",
  nom_fichier: "Avenant n° 1 – bail du lot 12 – Valenciennes.pdf",
  pages: [2, 3],
};

describe("SourcesList", () => {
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

  it("ouvre la pièce citée à sa première page, sans quitter la conversation", async () => {
    render(<SourcesList sources={[SOURCE]} />);
    fireEvent.click(screen.getByRole("button", { name: /Ouvrir Avenant n° 1.*page 2/ }));

    const visionneuse = await screen.findByTitle(`${SOURCE.nom_fichier}, page 2`);
    expect(visionneuse).toHaveAttribute("src", "blob:piece#page=2");
    expect(urls).toEqual([`/api/v1/documents/${SOURCE.document_id}/file`]);
  });

  it("passe d'une page citée à l'autre", async () => {
    render(<SourcesList sources={[SOURCE]} />);
    fireEvent.click(screen.getByRole("button", { name: /Ouvrir Avenant/ }));
    await screen.findByTitle(`${SOURCE.nom_fichier}, page 2`);

    fireEvent.click(screen.getByRole("button", { name: "p. 3" }));
    expect(await screen.findByTitle(`${SOURCE.nom_fichier}, page 3`)).toHaveAttribute("src", "blob:piece#page=3");
  });
});
