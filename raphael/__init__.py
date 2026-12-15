"""Raphael's own layer over the harness.

Everything here is additive: upstream files gain at most a one-line import, so a
rebase stays clean. Identity first; governance, skills policy and the native
accelerators live beside it rather than inside upstream modules.
"""

from raphael.persona import RAPHAEL_BODY_GUIDANCE, RAPHAEL_IDENTITY, RAPHAEL_OPERATING_FACTS

__version__ = "0.1.0"

__all__ = ["RAPHAEL_IDENTITY", "RAPHAEL_OPERATING_FACTS", "RAPHAEL_BODY_GUIDANCE", "__version__"]
