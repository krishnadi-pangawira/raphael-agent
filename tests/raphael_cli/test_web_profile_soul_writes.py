"""``GET/PUT /api/profiles/{name}/soul`` — the dashboard identity editor.

The path keeps its historical name for client compatibility; the document behind it is
``persona.py`` (Raphael's identity is code, not SOUL.md). The editor replaces the whole identity on
every Save, so a bare ``write_text()`` would truncate the file before the new body lands, and the
paired ``GET`` would then report the packaged default as if the user had never set one — the
editor's next Save would persist that default over the original.

Lives in its own module rather than ``test_web_server.py`` to keep the harness small and focused
on this one endpoint pair.
"""

from __future__ import annotations

import ast
import os
import stat
from pathlib import Path

import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient


PERSONA = "# Persona\n\nYou are a careful, terse assistant.\n"
PERSONA_SOURCE = (
    f"RAPHAEL_IDENTITY = {PERSONA!r}\n"
    'RAPHAEL_OPERATING_FACTS = "host facts"\n'
    'RAPHAEL_BODY_GUIDANCE = "body guidance"\n'
)


def _identity(path: Path) -> str:
    """The RAPHAEL_IDENTITY literal of a written persona.py (parsed, not imported)."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(
            getattr(t, "id", "") == "RAPHAEL_IDENTITY" for t in node.targets
        ):
            return node.value.value
    raise AssertionError(f"no RAPHAEL_IDENTITY in {path}")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("RAPHAEL_HOME", str(tmp_path))
    monkeypatch.setenv("RAPHAEL_DASHBOARD_SESSION_TOKEN", "soul-test-token")
    from raphael_cli import web_server

    with TestClient(web_server.app, raise_server_exceptions=False) as c:
        # web_server resolves _SESSION_TOKEN once, at import. Read it back from
        # the module instead of assuming the env var above won the race — any
        # test file that imports web_server earlier in the session fixes the
        # token before this fixture runs.
        c.headers["Authorization"] = f"Bearer {web_server._SESSION_TOKEN}"
        yield c


@pytest.fixture()
def profile_dir(tmp_path, monkeypatch) -> Path:
    """Create a real profile directory under the test RAPHAEL_HOME."""
    monkeypatch.setenv("RAPHAEL_HOME", str(tmp_path))
    from raphael_cli import profiles as profiles_mod

    d = profiles_mod.get_profile_dir("demo")
    d.mkdir(parents=True, exist_ok=True)
    # Identity marker (config.yaml is one; this fixture owns persona.py).
    (d / "config.yaml").write_text("{}\n")
    return d


class TestPersonaWriteDurability:
    def test_put_replaces_identity(self, client, profile_dir: Path):
        """Happy path: the editor's Save works and the other two blocks survive."""
        (profile_dir / "persona.py").write_text(PERSONA_SOURCE, encoding="utf-8")

        r = client.put("/api/profiles/demo/soul", json={"content": "# New\n"})

        assert r.status_code == 200, r.text
        assert _identity(profile_dir / "persona.py") == "# New\n"
        assert "host facts" in (profile_dir / "persona.py").read_text(encoding="utf-8")

    def test_put_creates_persona_when_absent(self, client, profile_dir: Path):
        """A first save has no prior file to preserve permissions from."""
        assert not (profile_dir / "persona.py").exists()

        r = client.put("/api/profiles/demo/soul", json={"content": PERSONA})

        assert r.status_code == 200, r.text
        assert _identity(profile_dir / "persona.py") == PERSONA

    def test_existing_persona_survives_an_interrupted_save(
        self, client, profile_dir: Path
    ):
        persona = profile_dir / "persona.py"
        persona.write_text(PERSONA_SOURCE, encoding="utf-8")
        original = persona.read_bytes()

        def boom(fd):
            raise OSError("simulated crash mid-write")

        # Scoped context so restoring os.fsync doesn't also undo the
        # RAPHAEL_HOME patch the client/profile_dir fixtures installed.
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(os, "fsync", boom)
            r = client.put(
                "/api/profiles/demo/soul", json={"content": "# clobbered\n"}
            )

        assert r.status_code == 500
        # The identity the user already had must survive verbatim...
        assert persona.read_bytes() == original
        # ...and the paired GET must not report it as never-set, which is what
        # would make the next Save persist an empty document.
        g = client.get("/api/profiles/demo/soul")
        assert g.status_code == 200, g.text
        assert g.json()["exists"] is True
        assert g.json()["content"] == PERSONA
        # No temp file left behind in the profile directory.
        assert list(profile_dir.glob("*.tmp")) == []

    @pytest.mark.platforms("posix")  # POSIX permission bits
    def test_existing_file_mode_is_preserved(self, client, profile_dir: Path):
        """Saving from the dashboard must not change the file's mode."""
        persona = profile_dir / "persona.py"
        persona.write_text(PERSONA_SOURCE, encoding="utf-8")
        os.chmod(persona, 0o644)

        r = client.put("/api/profiles/demo/soul", json={"content": "# New\n"})

        assert r.status_code == 200, r.text
        mode = stat.S_IMODE(persona.stat().st_mode)
        assert mode == 0o644, f"mode changed to {oct(mode)}"

    @pytest.mark.platforms("posix")  # POSIX permission bits
    def test_created_file_mode_is_not_tightened(self, client, profile_dir: Path):
        """The first-ever Save must not leave persona.py owner-only.

        There is no prior file to copy permissions from, and
        ``atomic_write_text`` swaps in a ``tempfile.mkstemp`` file (0600).
        """
        persona = profile_dir / "persona.py"
        assert not persona.exists()

        r = client.put("/api/profiles/demo/soul", json={"content": PERSONA})

        assert r.status_code == 200, r.text
        mode = stat.S_IMODE(persona.stat().st_mode)
        assert mode == 0o644, f"first save created persona.py as {oct(mode)}"


class TestPersonaReadReportsPresence:
    def test_no_override_reports_the_packaged_identity(self, client, profile_dir: Path):
        """The editor shows what the agent actually runs with, and says it is not an override."""
        from raphael.persona_packaged import RAPHAEL_IDENTITY

        assert not (profile_dir / "persona.py").exists()

        r = client.get("/api/profiles/demo/soul")

        assert r.status_code == 200, r.text
        assert r.json() == {"content": RAPHAEL_IDENTITY, "exists": False}

    def test_an_override_is_reported_present(self, client, profile_dir: Path):
        (profile_dir / "persona.py").write_text(PERSONA_SOURCE, encoding="utf-8")

        r = client.get("/api/profiles/demo/soul")

        assert r.status_code == 200, r.text
        assert r.json() == {"content": PERSONA, "exists": True}

    def test_a_computed_identity_falls_back_to_the_packaged_text(self, client, profile_dir: Path):
        """A non-literal assignment is not guessed at: showing repr(code) in the editor and then
        saving it would turn a program into a string."""
        from raphael.persona_packaged import RAPHAEL_IDENTITY

        (profile_dir / "persona.py").write_text(
            'RAPHAEL_IDENTITY = "a" + "b"\n', encoding="utf-8"
        )

        r = client.get("/api/profiles/demo/soul")

        assert r.status_code == 200, r.text
        assert r.json() == {"content": RAPHAEL_IDENTITY, "exists": True}
