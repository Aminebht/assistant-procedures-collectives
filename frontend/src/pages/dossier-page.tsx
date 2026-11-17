import { ArrowRight, Briefcase, FolderOpen, Landmark, MessageSquare, Plus, Scale, Wallet } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "@/api/endpoints";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AssistantDialog } from "@/features/assistant/assistant-dialog";
import { DocumentsCard } from "@/features/documents/documents-card";
import { ProcedureBadge } from "@/features/dossiers/procedure-badge";
import { GenerationDialog } from "@/features/generation/generation-dialog";
import { useAsync } from "@/lib/use-async";

const ONGLETS_GRISES = [
  { value: "procedure", label: "Procédure", icon: Scale },
  { value: "mandat", label: "Mandat", icon: Briefcase },
  { value: "endettement", label: "Endettement", icon: Wallet },
  { value: "administratif", label: "Administratif", icon: Landmark },
];

export function DossierPage() {
  const { id = "" } = useParams();
  const [assistantOuvert, setAssistantOuvert] = useState(false);
  const [generationOuverte, setGenerationOuverte] = useState(false);

  const dossier = useAsync(() => api.dossier(id), [id]);
  const pieces = useAsync(() => Promise.all([api.folders(id), api.documents(id)]), [id]);
  const generes = useAsync(() => api.generatedDocuments(id), [id]);

  if (dossier.loading) return <Spinner label="Chargement du dossier…" />;
  if (dossier.error || !dossier.data) {
    return <p className="text-destructive">{dossier.error?.message ?? "Dossier introuvable."}</p>;
  }
  const d = dossier.data;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <Tabs value="dossier">
        <TabsList>
          <TabsTrigger value="dossier">
            <FolderOpen className="h-4 w-4" aria-hidden /> Dossier
          </TabsTrigger>
          {ONGLETS_GRISES.map(({ value, label, icon: Icon }) => (
            <TabsTrigger key={value} value={value} disabled title="Pas encore disponible">
              <Icon className="h-4 w-4" aria-hidden /> {label}
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>

      <section className="overflow-hidden rounded-lg border border-border">
        <div className="flex flex-wrap items-center gap-3 bg-secondary px-6 py-5">
          <h1 className="text-2xl font-semibold">{d.nom}</h1>
          <ProcedureBadge procedure={d.procedure} />
        </div>
        <div className="bg-muted px-6 py-2 text-sm text-muted-foreground">Répertoire n° {d.numero_repertoire}</div>
      </section>

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="flex flex-col gap-4 bg-secondary p-5">
          <div className="flex items-start gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary">
              <Plus className="h-5 w-5 text-primary-foreground" aria-hidden />
            </span>
            <div>
              <h2 className="font-semibold">Génération documentaire</h2>
              <p className="text-sm text-muted-foreground">Courriers et notes à partir des gabarits de l'étude.</p>
            </div>
          </div>
          <Button className="self-start" onClick={() => setGenerationOuverte(true)}>
            Lancer une génération <ArrowRight className="h-4 w-4" />
          </Button>
        </Card>
        <Card className="flex flex-col gap-4 p-5">
          <div className="flex items-start gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary">
              <MessageSquare className="h-5 w-5 text-primary" aria-hidden />
            </span>
            <div>
              <h2 className="font-semibold">Interroger ce dossier</h2>
              <p className="text-sm text-muted-foreground">{d.documents_count} documents · réponses sourcées</p>
            </div>
          </div>
          <Button
            variant="outline"
            className="self-start"
            aria-label="Interroger ce dossier avec l'assistant"
            onClick={() => setAssistantOuvert(true)}
          >
            Poser une question <ArrowRight className="h-4 w-4" />
          </Button>
        </Card>
      </div>

      {pieces.loading || generes.loading ? (
        <Spinner label="Chargement des documents…" />
      ) : pieces.error || generes.error ? (
        <p role="alert" className="text-sm text-destructive">
          Les documents n'ont pas pu être chargés : {(pieces.error ?? generes.error)?.message}
        </p>
      ) : (
        <DocumentsCard
          folders={pieces.data?.[0] ?? []}
          documents={pieces.data?.[1] ?? []}
          generated={generes.data ?? []}
        />
      )}

      <AssistantDialog dossier={d} open={assistantOuvert} onOpenChange={setAssistantOuvert} />
      <GenerationDialog
        dossierId={d.id}
        open={generationOuverte}
        onOpenChange={setGenerationOuverte}
        onGenerated={generes.reload}
      />
    </div>
  );
}
