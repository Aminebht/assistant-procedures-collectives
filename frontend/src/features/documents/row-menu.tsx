import { Download, Eye, MoreHorizontal } from "lucide-react";
import { useState } from "react";
import { downloadFile } from "@/api/client";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

export function RowMenu({ path, fileName, onPreview }: { path: string; fileName: string; onPreview?: () => void }) {
  const [erreur, setErreur] = useState<string>();

  const telecharger = async () => {
    setErreur(undefined);
    try {
      await downloadFile(path, fileName);
    } catch (err) {
      setErreur(err instanceof Error ? err.message : "Téléchargement impossible.");
    }
  };

  return (
    <>
      {erreur && (
        <span role="alert" className="shrink-0 text-xs text-destructive">
          Échec du téléchargement : {erreur}
        </span>
      )}
      <DropdownMenu>
        <DropdownMenuTrigger
          aria-label={`Actions sur ${fileName}`}
          className="rounded-md p-1 text-muted-foreground opacity-0 hover:bg-muted focus:opacity-100 group-hover:opacity-100 data-[state=open]:opacity-100"
        >
          <MoreHorizontal className="h-4 w-4" />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          {onPreview && (
            <DropdownMenuItem onSelect={onPreview}>
              <Eye className="h-4 w-4" /> Aperçu
            </DropdownMenuItem>
          )}
          <DropdownMenuItem onSelect={() => void telecharger()}>
            <Download className="h-4 w-4" /> Télécharger
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </>
  );
}
