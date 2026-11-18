import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SourcesList } from "./sources-list";

const SOURCE = {
  document_id: "11111111-1111-4111-8111-111111111111",
  nom_fichier: "Avenant n° 1 – bail du lot 12 – Valenciennes.pdf",
  pages: [2, 3],
};

describe("SourcesList", () => {
  it("demande l'ouverture de la pièce citée, avec ses pages", () => {
    const onOpen = vi.fn();
    render(<SourcesList sources={[SOURCE]} onOpen={onOpen} />);
    fireEvent.click(screen.getByRole("button", { name: /Ouvrir Avenant n° 1.*page 2/ }));
    expect(onOpen).toHaveBeenCalledWith({
      documentId: SOURCE.document_id,
      nomFichier: SOURCE.nom_fichier,
      pages: [2, 3],
    });
  });
});
