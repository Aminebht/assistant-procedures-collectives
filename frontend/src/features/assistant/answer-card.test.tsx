import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Message } from "@/api/schemas";
import { AnswerCard } from "./answer-card";

const SOURCE = {
  document_id: "22222222-2222-4222-8222-222222222222",
  nom_fichier: "Contrat de prêt – Banque Sequana.pdf",
  pages: [1],
};

const MESSAGE: Message = {
  id: "m",
  role: "assistant",
  content: "| Banque | Montant |\n|---|---|\n| Banque Sequana | 85 000 000,00 € [1] |",
  status: "done",
  confidence: 1,
  sources: [SOURCE],
  verification: null,
  created_at: "2026-11-19T08:00:00Z",
};

describe("AnswerCard", () => {
  it("ouvre la pièce citée depuis un renvoi [n] de la réponse, même dans un tableau", () => {
    const onOpen = vi.fn();
    render(<AnswerCard message={MESSAGE} onOpenSource={onOpen} />);
    fireEvent.click(screen.getByRole("button", { name: /Ouvrir la source 1, Contrat de prêt/ }));
    expect(onOpen).toHaveBeenCalledWith({ documentId: SOURCE.document_id, nomFichier: SOURCE.nom_fichier, pages: [1] });
  });
});
