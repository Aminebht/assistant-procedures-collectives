import { CalendarDays, ChevronLeft, ChevronRight, Plus } from "lucide-react";
import { useMemo, useState } from "react";
import { api } from "@/api/endpoints";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { ReunionDialog } from "@/features/reunions/reunion-dialog";
import { addDays, startOfWeek, toIsoDate, weekDays, weekLabel } from "@/features/reunions/week";
import { formatTime } from "@/lib/format";
import { useAsync } from "@/lib/use-async";
import { cn } from "@/lib/utils";

const jourCourt = new Intl.DateTimeFormat("fr-FR", { weekday: "short" });
const jourLong = new Intl.DateTimeFormat("fr-FR", { weekday: "long", day: "numeric", month: "long" });
const parisDate = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" });

export function ComptesRendusPage() {
  const [selection, setSelection] = useState(() => new Date());
  const [dialogOuvert, setDialogOuvert] = useState(false);

  const debutSemaine = startOfWeek(selection).getTime();
  const jours = useMemo(() => weekDays(new Date(debutSemaine)), [debutSemaine]);
  const from = toIsoDate(jours[0]!);
  const to = toIsoDate(jours[6]!);
  const { data: reunions, loading, error, reload } = useAsync(() => api.reunions(from, to), [from, to]);

  const parJour = (jour: Date) =>
    (reunions ?? []).filter((r) => parisDate.format(new Date(r.debut)) === toIsoDate(jour));
  const duJour = parJour(selection);
  const titreJour = jourLong.format(selection);

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <section className="flex flex-wrap items-center gap-4 rounded-lg bg-secondary px-6 py-5">
        <CalendarDays className="h-6 w-6 text-primary" aria-hidden />
        <div>
          <h1 className="text-2xl font-semibold">Comptes Rendus</h1>
          <p className="text-sm text-muted-foreground">Planifiez les réunions de vos dossiers.</p>
        </div>
        <Button className="ml-auto" onClick={() => setDialogOuvert(true)}>
          <Plus className="h-4 w-4" /> Nouvelle réunion
        </Button>
      </section>

      <Card className="p-4">
        <div className="mb-4 flex items-center gap-2">
          <Button size="icon" variant="secondary" aria-label="Semaine précédente" onClick={() => setSelection(addDays(selection, -7))}>
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <Button size="icon" variant="secondary" aria-label="Semaine suivante" onClick={() => setSelection(addDays(selection, 7))}>
            <ChevronRight className="h-4 w-4" />
          </Button>
          <span className="font-semibold">{weekLabel(jours)}</span>
        </div>
        <div className="grid grid-cols-7 gap-2">
          {jours.map((jour) => {
            const actif = toIsoDate(jour) === toIsoDate(selection);
            return (
              <button
                key={toIsoDate(jour)}
                type="button"
                aria-pressed={actif}
                onClick={() => setSelection(jour)}
                className={cn("flex flex-col items-center gap-1 rounded-lg py-2 hover:bg-muted", actif && "bg-secondary hover:bg-secondary")}
              >
                <span className="font-mono text-xs uppercase text-muted-foreground">
                  {jourCourt.format(jour).replace(".", "")}
                </span>
                <span className="text-xl font-semibold">{jour.getDate()}</span>
                <span className={cn("h-1.5 w-1.5 rounded-full", parJour(jour).length > 0 ? "bg-primary" : "bg-transparent")} />
              </button>
            );
          })}
        </div>
      </Card>

      <Card>
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <h2 className="font-semibold first-letter:uppercase">{titreJour}</h2>
          <span className="text-sm text-muted-foreground">
            {duJour.length} réunion{duJour.length > 1 ? "s" : ""}
          </span>
        </div>
        {loading ? (
          <Spinner label="Chargement des réunions…" className="p-4" />
        ) : error ? (
          <p role="alert" className="p-6 text-center text-sm text-destructive">
            Les réunions n'ont pas pu être chargées : {error.message}
          </p>
        ) : duJour.length === 0 ? (
          <p className="p-6 text-center text-sm text-muted-foreground">Aucune réunion ce jour-là</p>
        ) : (
          <ul className="divide-y divide-border">
            {duJour.map((r) => (
              <li key={r.id} className="flex items-center gap-4 px-4 py-3 text-sm">
                <span className="w-24 shrink-0">
                  <span className="font-semibold">{formatTime(r.debut)}</span>{" "}
                  <span className="text-muted-foreground">{formatTime(r.fin)}</span>
                </span>
                <span className="flex-1">{r.sujet}</span>
                {r.dossier && <Badge variant="outline">{r.dossier.nom}</Badge>}
              </li>
            ))}
          </ul>
        )}
      </Card>

      <ReunionDialog
        open={dialogOuvert}
        defaultDate={toIsoDate(selection)}
        onOpenChange={setDialogOuvert}
        onCreated={reload}
      />
    </div>
  );
}
