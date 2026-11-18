import { MessageSquare, Plus, Search } from "lucide-react";
import { useState } from "react";
import { api } from "@/api/endpoints";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { Segmented } from "@/components/ui/tabs";
import { AssistantDialog } from "@/features/assistant/assistant-dialog";
import { DossierCard } from "@/features/dossiers/dossier-card";
import { useAsync } from "@/lib/use-async";

type Filtre = "actifs" | "archives";

export function HomePage() {
  const [filtre, setFiltre] = useState<Filtre>("actifs");
  const [recherche, setRecherche] = useState("");
  const [assistantOuvert, setAssistantOuvert] = useState(false);
  const { data: dossiers, loading, error } = useAsync(() => api.dossiers(filtre === "archives"), [filtre]);

  const terme = recherche.trim().toLowerCase();
  const visibles = (dossiers ?? []).filter((d) => d.nom.toLowerCase().includes(terme));

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <section className="flex min-h-40 flex-wrap items-center justify-between gap-4 rounded-lg bg-secondary px-8 py-6">
        <div>
          <h1 className="text-2xl font-semibold">Bienvenue sur l’Assistant procédures collectives</h1>
          <p className="text-muted-foreground">Gérez vos dossiers et documents efficacement.</p>
        </div>
        <Button
          variant="outline"
          aria-label="Interroger tout le portefeuille avec l'assistant"
          onClick={() => setAssistantOuvert(true)}
        >
          <MessageSquare className="h-4 w-4 text-primary" /> Interroger mon portefeuille
        </Button>
      </section>
      <AssistantDialog dossier={null} open={assistantOuvert} onOpenChange={setAssistantOuvert} />

      <div className="flex items-center gap-3">
        <h2 className="text-xl font-semibold">{filtre === "actifs" ? "Dossiers actifs" : "Dossiers archivés"}</h2>
        <Button size="icon" variant="secondary" aria-label="Nouveau dossier" disabled title="Pas encore disponible">
          <Plus className="h-4 w-4" />
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative w-72">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
          <Input
            className="pl-9"
            placeholder="Rechercher un dossier..."
            value={recherche}
            onChange={(e) => setRecherche(e.target.value)}
          />
        </div>
        <Segmented
          label="Filtrer les dossiers"
          value={filtre}
          onChange={setFiltre}
          options={[
            { value: "actifs", label: "Actifs" },
            { value: "archives", label: "Archivés" },
          ]}
        />
      </div>

      {loading ? (
        <Spinner label="Chargement des dossiers…" />
      ) : error ? (
        <p className="text-destructive">{error.message}</p>
      ) : visibles.length === 0 ? (
        <EmptyState title="Aucun dossier" subtitle="Aucun dossier ne correspond à ces critères." />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {visibles.map((dossier) => (
            <DossierCard key={dossier.id} dossier={dossier} />
          ))}
        </div>
      )}
    </div>
  );
}
