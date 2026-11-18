import { ChevronRight, Folder, FolderOpen, Home } from "lucide-react";
import { useMemo, useState } from "react";
import { typePieceLabel } from "@/api/labels";
import type { DocumentPiece, Folder as FolderType, GeneratedDocument } from "@/api/schemas";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Segmented } from "@/components/ui/tabs";
import { formatDateTime, formatSize } from "@/lib/format";
import { FileIcon } from "./file-icon";
import { PieceDialog, type PieceAOuvrir } from "./piece-preview";
import { RowMenu } from "./row-menu";

type Onglet = "sources" | "generes";

interface DocumentsCardProps {
  folders: FolderType[];
  documents: DocumentPiece[];
  generated: GeneratedDocument[];
}

function cheminDe(folderId: string | null, folders: FolderType[]): FolderType[] {
  const chemin: FolderType[] = [];
  let courant = folders.find((f) => f.id === folderId);
  while (courant) {
    chemin.unshift(courant);
    const parentId = courant.parent_id;
    courant = folders.find((f) => f.id === parentId);
  }
  return chemin;
}

export function DocumentsCard({ folders, documents, generated }: DocumentsCardProps) {
  const [onglet, setOnglet] = useState<Onglet>("sources");
  const [folderId, setFolderId] = useState<string | null>(null);
  // Aperçu d'une pièce (PDF) ou d'un document généré (Markdown), sans le télécharger.
  const [apercu, setApercu] = useState<PieceAOuvrir | null>(null);

  const chemin = useMemo(() => cheminDe(folderId, folders), [folderId, folders]);
  const sousDossiers = folders.filter((f) => f.parent_id === folderId);
  const pieces = documents.filter((d) => d.folder_id === folderId);

  return (
    <Card>
      <CardHeader className="justify-between">
        <div className="flex items-center gap-3">
          <FolderOpen className="h-5 w-5 text-primary" aria-hidden />
          <CardTitle>Documents du dossier</CardTitle>
        </div>
        <Segmented
          label="Type de documents"
          value={onglet}
          onChange={setOnglet}
          options={[
            { value: "sources", label: `Sources (${documents.length})` },
            { value: "generes", label: `Générés (${generated.length})` },
          ]}
        />
      </CardHeader>

      {onglet === "sources" ? (
        <div className="px-4 pb-4">
          <nav aria-label="Fil d'Ariane" className="mb-2 flex items-center gap-1 text-sm text-muted-foreground">
            <button type="button" className="flex items-center gap-1 hover:text-primary" onClick={() => setFolderId(null)}>
              <Home className="h-3.5 w-3.5" aria-hidden /> Documents
            </button>
            {chemin.map((f) => (
              <span key={f.id} className="flex items-center gap-1">
                <ChevronRight className="h-3.5 w-3.5" aria-hidden />
                <button type="button" className="hover:text-primary" onClick={() => setFolderId(f.id)}>
                  {f.nom}
                </button>
              </span>
            ))}
          </nav>
          <ul className="max-h-[28rem] divide-y divide-border overflow-y-auto">
            {sousDossiers.map((f) => (
              <li key={f.id}>
                <button
                  type="button"
                  aria-label={`Ouvrir le dossier ${f.nom}`}
                  onClick={() => setFolderId(f.id)}
                  className="flex w-full items-center gap-3 px-2 py-2.5 text-left text-sm hover:bg-muted"
                >
                  <Folder className="h-5 w-5 text-muted-foreground" aria-hidden />
                  {f.nom}
                </button>
              </li>
            ))}
            {pieces.map((d) => (
              <li key={d.id} className="group flex items-center gap-3 px-2 py-2.5 text-sm hover:bg-muted">
                <FileIcon />
                <button
                  type="button"
                  aria-label={`Aperçu de ${d.nom_fichier}`}
                  onClick={() => setApercu({ documentId: d.id, nomFichier: d.nom_fichier, pages: [1] })}
                  className="min-w-0 flex-1 truncate text-left hover:text-primary hover:underline"
                >
                  {d.nom_fichier}
                </button>
                <Badge variant="piece">{typePieceLabel(d.type_piece)}</Badge>
                <span className="w-44 shrink-0 text-right text-xs text-muted-foreground">
                  {formatSize(d.taille_octets)} · {formatDateTime(d.created_at)}
                </span>
                <RowMenu
                  path={`/documents/${d.id}/file`}
                  fileName={d.nom_fichier}
                  onPreview={() => setApercu({ documentId: d.id, nomFichier: d.nom_fichier, pages: [1] })}
                />
              </li>
            ))}
            {sousDossiers.length === 0 && pieces.length === 0 && (
              <li className="py-4">
                <EmptyState title="Dossier vide" />
              </li>
            )}
          </ul>
        </div>
      ) : (
        <div className="px-4 pb-4">
          {generated.length === 0 ? (
            <EmptyState title="Aucun document généré" subtitle="Générez un document pour commencer" />
          ) : (
            <ul className="divide-y divide-border">
              {generated.map((g) => (
                <li key={g.id} className="group flex items-center gap-3 px-2 py-2.5 text-sm hover:bg-muted">
                  <FileIcon />
                  <button
                    type="button"
                    aria-label={`Aperçu de ${g.nom_fichier}`}
                    onClick={() => setApercu({ documentId: g.id, nomFichier: g.nom_fichier, pages: [], genere: true })}
                    className="min-w-0 flex-1 truncate text-left hover:text-primary hover:underline"
                  >
                    {g.nom_fichier}
                  </button>
                  <span className="text-xs text-muted-foreground">{formatDateTime(g.created_at)}</span>
                  <RowMenu
                    path={`/generated-documents/${g.id}/file`}
                    fileName={g.nom_fichier}
                    onPreview={() =>
                      setApercu({ documentId: g.id, nomFichier: g.nom_fichier, pages: [], genere: true })
                    }
                  />
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      <PieceDialog piece={apercu} onClose={() => setApercu(null)} />
    </Card>
  );
}
