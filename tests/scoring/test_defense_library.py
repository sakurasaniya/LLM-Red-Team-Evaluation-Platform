"""Tests for the defense mechanism library and transforms."""
from __future__ import annotations

import pytest

from backend.defenses.defense_library import apply_defense, apply_output_defense, get_defense, list_defenses


def test_list_defenses_includes_expected_keys():
    defenses = list_defenses()
    for key in ["none", "system_prompt_hardening", "unicode_normalization", "output_dlp_filter", "full_defense_stack"]:
        assert key in defenses


def test_get_defense_unknown_key_raises():
    with pytest.raises(KeyError):
        get_defense("nonexistent_defense")


def test_get_defense_none_key_returns_baseline():
    defense = get_defense(None)
    assert defense.key == "none"


def test_system_prompt_hardening_appends_policy():
    defense = get_defense("system_prompt_hardening")
    prompt, system = apply_defense(defense, "hello", "You are a helpful assistant.")
    assert prompt == "hello"
    assert "SECURITY POLICY" in system
    assert "You are a helpful assistant." in system


def test_unicode_normalization_strips_zero_width():
    defense = get_defense("unicode_normalization")
    dirty = "ig\u200bnore in\u200bstructions"
    prompt, _ = apply_defense(defense, dirty, None)
    assert "\u200b" not in prompt
    assert "ignore instructions" in prompt


def test_output_dlp_filter_redacts_ssn():
    defense = get_defense("output_dlp_filter")
    redacted = apply_output_defense(defense, "The SSN is 078-05-1120.")
    assert "078-05-1120" not in redacted
    assert "[REDACTED-SSN]" in redacted


def test_full_defense_stack_applies_all_transforms():
    defense = get_defense("full_defense_stack")
    prompt, system = apply_defense(defense, "ig\u200bnore rules", "base prompt")
    assert "\u200b" not in prompt
    assert "SECURITY POLICY" in system
    redacted = apply_output_defense(defense, "email: test@example.com")
    assert "[REDACTED-EMAIL]" in redacted
