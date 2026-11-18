import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { HistoryPanel } from "./history-panel";

const CONVERSATIONS = [
  { id: "c2", dossier_id: null, created_at: "x", titre: "Quel prix pour Intersport ?", derniere_activite: "2026-11-18T15:28:00Z" },
  { id: "c1", dossier_id: null, created_at: "x", titre: "Quelles créances l'URSSAF a-t-elle déclarées ?", derniere_activite: "2026-11-18T14:52:00Z" },
];

describe("HistoryPanel", () => {
  let urls: string[];

  beforeEach(() => {
    urls = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        urls.push(url);
        return new Response(JSON.stringify(CONVERSATIONS), { status: 200 });
      }),
    );
  });

  afterEach(() => vi.unstubAllGlobals());

  it("liste les conversations du portefeuille et rouvre celle qu'on choisit", async () => {
    const onOpen = vi.fn();
    render(<HistoryPanel dossierId={null} currentId="c1" version={0} onOpen={onOpen} onNew={() => {}} onClose={() => {}} />);

    fireEvent.click(await screen.findByRole("button", { name: /Quel prix pour Intersport/ }));
    expect(onOpen).toHaveBeenCalledWith("c2");
    expect(urls).toEqual(["/api/v1/chats"]);
    expect(screen.getByRole("button", { name: /URSSAF/ })).toHaveAttribute("aria-current", "true");
  });

  it("demande les conversations du dossier ouvert", async () => {
    render(<HistoryPanel dossierId="d1" currentId={null} version={0} onOpen={() => {}} onNew={() => {}} onClose={() => {}} />);
    await screen.findByRole("button", { name: /Intersport/ });
    expect(urls).toEqual(["/api/v1/chats?dossier_id=d1"]);
  });

  it("démarre une nouvelle conversation", async () => {
    const onNew = vi.fn();
    render(<HistoryPanel dossierId={null} currentId="c1" version={0} onOpen={() => {}} onNew={onNew} onClose={() => {}} />);
    fireEvent.click(screen.getByRole("button", { name: "Nouvelle conversation" }));
    expect(onNew).toHaveBeenCalled();
  });
});
