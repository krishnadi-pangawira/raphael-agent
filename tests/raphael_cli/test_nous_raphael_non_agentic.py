"""Tests for the Nous-Raphael-3/4 non-agentic warning detector.

Prior to this check, the warning fired on any model whose name contained
``"raphael"`` anywhere (case-insensitive). That false-positived on unrelated
local Modelfiles such as ``raphael-brain:qwen3-14b-ctx16k`` — a tool-capable
Qwen3 wrapper that happens to live under the "raphael" tag namespace.

``is_nous_raphael_non_agentic`` should only match the actual Nous Research
Raphael-3 / Raphael-4 chat family.
"""

from __future__ import annotations

import pytest

from raphael_cli.model_switch import (
    _RAPHAEL_MODEL_WARNING,
    _check_raphael_model_warning,
    is_nous_raphael_non_agentic,
)


@pytest.mark.parametrize(
    "model_name",
    [
        "NousResearch/Raphael-3-Llama-3.1-70B",
        "NousResearch/Raphael-3-Llama-3.1-405B",
        "raphael-3",
        "Raphael-3",
        "raphael-4",
        "raphael-4-405b",
        "raphael_4_70b",
        "openrouter/raphael3:70b",
        "openrouter/nousresearch/raphael-4-405b",
        "NousResearch/Raphael3",
        "raphael-3.1",
    ],
)
def test_matches_real_nous_raphael_chat_models(model_name: str) -> None:
    assert is_nous_raphael_non_agentic(model_name), (
        f"expected {model_name!r} to be flagged as Nous Raphael 3/4"
    )
    assert _check_raphael_model_warning(model_name) == _RAPHAEL_MODEL_WARNING


