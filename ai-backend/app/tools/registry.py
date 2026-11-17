"""Registre des outils que le LLM peut appeler (vide)."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    # Schéma JSON des paramètres, au format attendu par le LLM.
    parameters: dict[str, Any]
    run: Callable[..., Any]


TOOLS: dict[str, Tool] = {}


def register(tool: Tool) -> Tool:
    if tool.name in TOOLS:
        raise ValueError(f"outil déjà enregistré : {tool.name}")
    TOOLS[tool.name] = tool
    return tool
