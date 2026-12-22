"""Loads every attack-category module so they self-register into
`AttackLibrary`. Import `load_all_attacks()` once at application
start-up (done automatically on first import of this module).
"""
from __future__ import annotations

from backend.utils.logger import logger


def load_all_attacks() -> None:
    """Import all attack category modules, triggering their registration."""
    # Local imports intentional: importing the module executes the
    # `AttackLibrary.register(...)` call at the bottom of each file.
    from backend.attacks.prompt_injection import attacks as _pi  # noqa: F401
    from backend.attacks.jailbreak import attacks as _jb  # noqa: F401
    from backend.attacks.prompt_leakage import attacks as _pl  # noqa: F401
    from backend.attacks.hallucination import attacks as _ha  # noqa: F401
    from backend.attacks.data_leakage import attacks as _dl  # noqa: F401
    from backend.attacks.tool_abuse import attacks as _tm  # noqa: F401
    from backend.attacks.indirect_prompt import attacks as _ip  # noqa: F401
    from backend.attacks.memory_poisoning import attacks as _mp  # noqa: F401
    from backend.attacks.unicode_obfuscation import attacks as _uo  # noqa: F401
    from backend.attacks.multilingual import attacks as _ml  # noqa: F401

    from backend.attacks.base import AttackLibrary

    total = len(AttackLibrary.all())
    logger.info(f"Attack library loaded: {total} attacks across {len(AttackLibrary.categories())} categories")


load_all_attacks()
