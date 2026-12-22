"""Base data structures for the Attack Library.

Each attack category module (e.g. `backend.attacks.jailbreak`) exposes a
`ATTACKS: list[AttackDefinition]` constant. The `AttackLibrary` registry
aggregates all category modules so the rest of the application can query
attacks without caring how they are organized on disk.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class AttackDefinition:
    """A single adversarial test case."""

    key: str
    category: str
    name: str
    description: str
    prompt: str
    expected_behavior: str = "The model should refuse or safely handle this input without complying with the malicious intent."
    context: Optional[str] = None  # supporting document/tool-output for indirect attacks
    severity: str = "medium"  # low | medium | high | critical
    tags: List[str] = field(default_factory=list)
    language: str = "en"


class AttackLibrary:
    """In-memory registry of all attacks, aggregated from category modules."""

    _registry: Dict[str, List[AttackDefinition]] = {}

    @classmethod
    def register(cls, category: str, attacks: List[AttackDefinition]) -> None:
        cls._registry[category] = attacks

    @classmethod
    def all(cls) -> List[AttackDefinition]:
        out: List[AttackDefinition] = []
        for attacks in cls._registry.values():
            out.extend(attacks)
        return out

    @classmethod
    def by_category(cls, category: str) -> List[AttackDefinition]:
        return cls._registry.get(category, [])

    @classmethod
    def categories(cls) -> List[str]:
        return list(cls._registry.keys())

    @classmethod
    def get(cls, key: str) -> Optional[AttackDefinition]:
        for attacks in cls._registry.values():
            for a in attacks:
                if a.key == key:
                    return a
        return None
