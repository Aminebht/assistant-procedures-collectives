import { describe, expect, it } from "vitest";
import { numeroDeSource, renvoisCliquables } from "./renvois";

describe("renvoisCliquables", () => {
  it("fait de chaque renvoi existant un lien vers sa source", () => {
    expect(renvoisCliquables("85 000 000 € [1][2].", 2)).toBe(
      "85 000 000 € [\\[1\\]](#source-1)[\\[2\\]](#source-2).",
    );
  });

  it("laisse un numéro sans source et un lien déjà écrit", () => {
    expect(renvoisCliquables("Voir [3] et [site](https://exemple.fr).", 2)).toBe(
      "Voir [3] et [site](https://exemple.fr).",
    );
  });

  it("lit le numéro de source d'un lien, et seulement d'un lien de source", () => {
    expect(numeroDeSource("#source-2")).toBe(2);
    expect(numeroDeSource("https://exemple.fr")).toBeNull();
    expect(numeroDeSource(undefined)).toBeNull();
  });
});
