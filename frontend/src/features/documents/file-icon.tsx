import { FileText } from "lucide-react";

export function FileIcon() {
  return (
    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-red-50">
      <FileText className="h-4 w-4 text-red-600" aria-hidden />
    </span>
  );
}
