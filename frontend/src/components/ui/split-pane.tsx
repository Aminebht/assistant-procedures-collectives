import { useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { cn } from "@/lib/utils";

const PAS_CLAVIER = 0.05;

function lireRatio(cle: string | undefined, defaut: number): number {
  if (!cle) return defaut;
  try {
    const valeur = Number(localStorage.getItem(cle));
    return Number.isFinite(valeur) && valeur > 0 && valeur < 1 ? valeur : defaut;
  } catch {
    return defaut;
  }
}

/**
 * Deux panneaux côte à côte, séparés par une barre qu'on fait glisser (souris, toucher), qu'on
 * déplace au clavier (flèches gauche et droite) ou qu'on remet au milieu (double clic). Sans
 * panneau de droite, celui de gauche prend toute la largeur ; il reste au même endroit de
 * l'arbre, donc son état (une conversation en cours) n'est pas perdu à l'ouverture.
 *
 * `cle` : la largeur choisie est retenue dans le navigateur, pour ce seul utilisateur.
 * `leftHidden` : masque le panneau de gauche et la barre sans le démonter (son état est gardé) ;
 * le panneau de droite prend alors toute la largeur.
 * `onCollapse` : tirer la barre au-delà de la moitié de la largeur minimale (ou flèche gauche
 * au minimum) replie le panneau de gauche, comme une barre latérale d'éditeur. La largeur
 * retenue reste la dernière choisie, pour la réouverture.
 */
export function SplitPane({
  left,
  right,
  label,
  cle,
  leftHidden = false,
  onCollapse,
  defaultRatio = 0.5,
  min = 0.25,
  max = 0.75,
}: {
  left: ReactNode;
  right?: ReactNode;
  leftHidden?: boolean;
  onCollapse?: () => void;
  label: string;
  cle?: string;
  defaultRatio?: number;
  min?: number;
  max?: number;
}) {
  const conteneur = useRef<HTMLDivElement>(null);
  const [ratio, setRatioBrut] = useState(() => lireRatio(cle, defaultRatio));
  const [glisse, setGlisse] = useState(false);

  const setRatio = (valeur: number) => {
    const borne = Math.min(max, Math.max(min, valeur));
    setRatioBrut(borne);
    if (cle) {
      try {
        localStorage.setItem(cle, String(borne));
      } catch {
        // Stockage indisponible (navigation privée) : la largeur ne sera pas retenue.
      }
    }
  };

  const deplacer = (event: PointerEvent<HTMLDivElement>) => {
    const rect = conteneur.current?.getBoundingClientRect();
    if (!glisse || !rect || rect.width === 0) return;
    const position = (event.clientX - rect.left) / rect.width;
    if (!Number.isFinite(position)) return;
    if (onCollapse && position < min / 2) {
      event.currentTarget.releasePointerCapture?.(event.pointerId);
      setGlisse(false);
      onCollapse();
      return;
    }
    setRatio(position);
  };

  const clavier = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "ArrowLeft" && onCollapse && ratio <= min) onCollapse();
    else if (event.key === "ArrowLeft") setRatio(ratio - PAS_CLAVIER);
    else if (event.key === "ArrowRight") setRatio(ratio + PAS_CLAVIER);
    else return;
    event.preventDefault();
  };

  return (
    <div ref={conteneur} className={cn("flex h-full w-full", glisse && "select-none")}>
      <div
        className={cn("h-full min-w-0", leftHidden && right && "hidden")}
        style={right ? { flex: `0 0 ${ratio * 100}%` } : { flex: "1 1 auto" }}
      >
        {left}
      </div>
      {right && (
        <>
          {/* Sans barre quand la gauche est masquée ; la place reste, pour ne pas démonter la droite. */}
          {leftHidden ? null : (
          <div
            role="separator"
            aria-orientation="vertical"
            aria-label={label}
            aria-valuemin={Math.round(min * 100)}
            aria-valuemax={Math.round(max * 100)}
            aria-valuenow={Math.round(ratio * 100)}
            tabIndex={0}
            onPointerDown={(event) => {
              event.currentTarget.setPointerCapture?.(event.pointerId);
              setGlisse(true);
            }}
            onPointerMove={deplacer}
            onPointerUp={(event) => {
              event.currentTarget.releasePointerCapture?.(event.pointerId);
              setGlisse(false);
            }}
            onKeyDown={clavier}
            onDoubleClick={() => setRatio(defaultRatio)}
            className={cn(
              "relative w-2 shrink-0 cursor-col-resize touch-none bg-border/60 transition-colors hover:bg-primary/30 focus-visible:bg-primary/40 focus-visible:outline-none",
              glisse && "bg-primary/40",
            )}
          >
            <span className="absolute left-1/2 top-1/2 h-8 w-0.5 -translate-x-1/2 -translate-y-1/2 rounded bg-muted-foreground/50" />
          </div>
          )}
          {/* Pendant le glissement, la visionneuse PDF ne doit pas capter le pointeur. */}
          <div className={cn("h-full min-w-0 flex-1", glisse && "pointer-events-none")}>{right}</div>
        </>
      )}
    </div>
  );
}
