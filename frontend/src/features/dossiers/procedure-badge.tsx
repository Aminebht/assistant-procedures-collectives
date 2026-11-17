import { Scale } from "lucide-react";
import { PROCEDURE_LABELS } from "@/api/labels";
import type { Procedure } from "@/api/schemas";
import { Badge } from "@/components/ui/badge";

export function ProcedureBadge({ procedure }: { procedure: Procedure }) {
  return (
    <Badge variant="procedure">
      <Scale className="h-3 w-3" aria-hidden />
      {PROCEDURE_LABELS[procedure]}
    </Badge>
  );
}
