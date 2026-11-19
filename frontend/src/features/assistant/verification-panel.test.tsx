import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Verification } from "@/api/schemas";
import { VerificationPanel } from "./verification-panel";

const SOURCE = {
  document_id: "11111111-1111-4111-8111-111111111111",
  nom_fichier: "Offre de reprise – Sportéa Reprise (initiale, 03-04-2023).pdf",
  pages: [1],
};
const SOURCES = [SOURCE];

const VERIFICATION: Verification = {
  affirmations: [
    { texte: "Prix total de 1 200 000 €", renvois: [1], verdict: "confirmee", explication: "" },
    {
      texte: "L'offre initiale reprend 64 salariés",
      renvois: [1],
      verdict: "contredite",
      explication: "L'extrait indique 41 salariés repris sur 52.",
    },
  ],
  appuyees: 1,
  total: 2,
  modele: "gemini-3.5-flash-lite",
};

describe("VerificationPanel", () => {
  it("résume la part des affirmations appuyées et montre d'abord celles à vérifier", () => {
    render(<VerificationPanel verification={VERIFICATION} sources={SOURCES} onOpenSource={vi.fn()} />);
    expect(screen.getByRole("progressbar")).toHaveAccessibleName(
      "Affirmations appuyées par les pièces citées : 1 sur 2",
    );
    const aVerifier = screen.getByRole("list", { name: "Affirmations à vérifier" });
    expect(aVerifier).toHaveTextContent("Contredite");
    expect(aVerifier).toHaveTextContent("64 salariés");
    expect(aVerifier).toHaveTextContent("41 salariés repris sur 52");
    expect(aVerifier).not.toHaveTextContent("1 200 000");
  });

  it("ouvre la pièce citée depuis le renvoi d'une affirmation", () => {
    const onOpen = vi.fn();
    render(<VerificationPanel verification={VERIFICATION} sources={SOURCES} onOpenSource={onOpen} />);
    fireEvent.click(screen.getByRole("button", { name: /Ouvrir la source 1/ }));
    expect(onOpen).toHaveBeenCalledWith({
      documentId: SOURCE.document_id,
      nomFichier: SOURCE.nom_fichier,
      pages: [1],
    });
  });
});
