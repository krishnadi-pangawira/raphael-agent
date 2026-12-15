"""Deterministic action governance.

Raphael's autonomy contract, in code rather than in prose:

* ``reversible`` — run it silently. Undo path = checkpoints/rollback.
* ``irreversible`` — exactly one confirmation (data loss, key/identity rotation,
  destructive DB/host ops, forced pushes).
* ``publish`` — confirm unless the action was explicitly requested this turn
  (posting, sending mail, merging PRs, pushing to a shared remote).
* ``denied`` — a hard block. Never a prompt, never downgraded, wins over every
  mode including yolo.

The same policy lives twice: in Rust (``native/governance-engine``) for the hot
path, and here as the fallback used when that library has not been built.
``tests/raphael/test_raphael_body.py`` cross-checks the two when the library exists.
No LLM call, no config read, no I/O: classify(text) is a pure function of the
text and the deny list.

Matching is per *simple command*, not per raw string. The action is split on
shell control operators, wrappers (``sudo``, ``env``, ``timeout``, ``xargs`` …)
are peeled off, and ``bash -c '…'`` / ``eval`` / ``$(…)`` / backticks are
unwrapped before the verb is classified. A destructive word inside an argument
— ``grep "rm -rf"``, ``git commit -m "delete from cache"``, ``sed 's/deploy/x/'``
— is text, not an action; the command being run is what decides the class. A
compound line takes the worst verdict of its parts.
"""

from __future__ import annotations

import ctypes
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

REVERSIBLE = "reversible"
IRREVERSIBLE = "irreversible"
PUBLISH = "publish"
DENIED = "denied"

_VERDICTS = (REVERSIBLE, IRREVERSIBLE, PUBLISH, DENIED)

_RANK = {REVERSIBLE: 0, PUBLISH: 1, IRREVERSIBLE: 2}
_BY_RANK = {rank: verdict for verdict, rank in _RANK.items()}

# Autonomy levels (approvals.governance.level): the user-facing dial over the verdict ladder.
AUTONOMY_LEVELS = {0: "observer", 1: "advisor", 2: "assistant", 3: "operator", 4: "delegate"}
DEFAULT_AUTONOMY_LEVEL = 2


def autonomy_level(raw: object) -> int:
    """Clamp a config value to 0-4; anything unreadable means the default (assistant)."""
    try:
        level = int(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return DEFAULT_AUTONOMY_LEVEL
    return min(max(level, 0), 4)


def at_level(verdict: str, level: int) -> str:
    """The effective verdict under autonomy *level*.

    0 observer: no command runs — every action is blocked like a deny.
    1 advisor: every command needs one explicit confirmation.
    2 assistant (default): reversible silent; irreversible and publish confirm.
    3 operator: publishes run silently too; only irreversible confirms.
    4 delegate: nothing from governance confirms.
    Denied is never lifted by a level; upstream dangerous-pattern detectors
    still apply on top of the ladder.
    """
    if verdict == DENIED or level <= 0:
        return DENIED
    if level == 1:
        return IRREVERSIBLE
    if level >= 4:
        return REVERSIBLE
    if level == 3 and verdict == PUBLISH:
        return REVERSIBLE
    return verdict

_SHELLS = frozenset({"bash", "sh", "zsh", "dash", "ksh", "ash", "fish"})

# Commands that only wrap another command; their own flags carry no decision.
_WRAPPERS = frozenset({
    "sudo", "doas", "env", "nohup", "command", "builtin", "exec", "time",
    "nice", "ionice", "stdbuf", "xargs", "setsid", "unbuffer", "timeout",
    "chroot",
})

# Wrapper flags that consume the next token as their value. Per wrapper, because
# ``sudo -n`` takes nothing while ``nice -n 10`` and ``xargs -n 1`` do.
_WRAPPER_VALUE_FLAGS = {
    "sudo": frozenset({"-u", "--user", "-g", "--group", "-p", "--prompt",
                       "-C", "--close-from", "-D", "--chdir", "-R", "--chroot",
                       "-T", "--command-timeout"}),
    "doas": frozenset({"-u"}),
    "env": frozenset({"-u", "--unset", "-C", "--chdir", "-S", "--split-string"}),
    "timeout": frozenset({"-s", "--signal", "-k", "--kill-after"}),
    "nice": frozenset({"-n", "--adjustment"}),
    "ionice": frozenset({"-c", "--class", "-n", "--classdata"}),
    "stdbuf": frozenset({"-i", "-o", "-e"}),
    "xargs": frozenset({"-I", "-n", "-L", "-P", "-s", "-d", "-E", "-a"}),
    "time": frozenset({"-f", "--format", "-o", "--output"}),
    "exec": frozenset({"-a"}),
}

# The command itself destroys data, a host, or an identity: irreversible.
_DESTRUCTIVE_VERBS = frozenset({
    "rm", "rmdir", "unlink", "shred", "dd", "wipefs", "wipe", "mkswap",
    "swapoff", "fdisk", "sfdisk", "parted", "sgdisk", "blkdiscard",
    "kill", "killall", "pkill", "skill",
    "shutdown", "reboot", "halt", "poweroff",
    "passwd", "chpasswd", "userdel", "groupdel",
})

# curl/wget flags that send a body or pick a non-read method.
_HTTP_BODY_FLAGS = frozenset({
    "-d", "--data", "--data-raw", "--data-binary", "--data-urlencode",
    "--json", "-F", "--form", "-T", "--upload-file", "--post-data",
    "--post-file",
})

_SQL_DESTRUCTIVE = (
    "delete from", "drop table", "drop database", "drop schema", "drop index",
    "drop view", "truncate table", "truncate ", "alter table",
)

_LIB_NAMES = ("libraphael_governance.so", "libraphael_governance.dylib", "raphael_governance.dll")


# ── shell parsing ──────────────────────────────────────────────────────────────


def _take_word(text: str) -> tuple[str, str]:
    """First whitespace-delimited word (quotes respected) and the remainder."""
    text = text.lstrip()
    out: list[str] = []
    quote = ""
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if quote:
            out.append(c)
            if c == "\\" and quote == '"' and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == quote:
                quote = ""
            i += 1
            continue
        if c in "'\"":
            quote = c
            out.append(c)
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            out.append(c)
            out.append(text[i + 1])
            i += 2
            continue
        if c.isspace():
            break
        out.append(c)
        i += 1
    return "".join(out), text[i:]


def _basename(word: str) -> str:
    return word.rsplit("/", 1)[-1] if word else ""


def _unquote(text: str) -> str:
    """Drop one layer of matching quotes around the whole string."""
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    return text


def _is_assignment(word: str) -> bool:
    """``FOO=bar`` (an environment assignment, not a command)."""
    name, sep, _ = word.partition("=")
    return bool(sep) and bool(name) and (name[0].isalpha() or name[0] == "_") and all(
        ch.isalnum() or ch == "_" for ch in name
    )


def _skip_flags(text: str, value_flags: frozenset[str]) -> str:
    """Drop leading ``-x`` flags (and the values of flags that take one)."""
    while True:
        word, rest = _take_word(text)
        if not word or not word.startswith("-"):
            return text
        text = rest
        if word in value_flags:
            _, text = _take_word(text)


def _skip_wrapper(bare: str, rest: str) -> str:
    """Remainder after a wrapper's own flags/assignments, i.e. the wrapped command."""
    value_flags = _WRAPPER_VALUE_FLAGS.get(bare, frozenset())
    text = rest
    if bare in ("timeout", "chroot"):
        text = _skip_flags(text, value_flags)
        _, text = _take_word(text)  # duration / new root
        return text
    while True:
        word, tail = _take_word(text)
        if not word:
            return tail
        if _is_assignment(word):
            text = tail
            continue
        if word.startswith("-"):
            text = tail
            if word in value_flags:
                _, text = _take_word(text)
            continue
        return text


def _shell_payload(rest: str) -> str | None:
    """The script passed after ``bash -c`` / ``sh -lc`` etc., if any."""
    text = rest
    while True:
        word, tail = _take_word(text)
        if not word:
            return None
        if word == "-c" or (
            word.startswith("-")
            and not word.startswith("--")
            and "c" in word[1:]
            and word[1:].isalnum()
        ):
            return tail
        text = tail


def _normalize(text: str, depth: int = 0) -> str:
    """Strip wrappers and unwrap shell payloads until a real command is left."""
    if depth > 4:
        return text.strip()
    while True:
        text = text.lstrip().lstrip("(").lstrip()
        if text.startswith("!") and not text.startswith("!="):
            text = text[1:]
            continue
        word, rest = _take_word(text)
        if not word:
            return ""
        bare = _basename(word)
        if _is_assignment(word):
            text = rest
            continue
        if bare in _SHELLS:
            payload = _shell_payload(rest)
            if payload is not None:
                return _normalize(_unquote(payload), depth + 1)
            return f"{bare} {rest}".strip()
        if bare == "eval":
            return _normalize(_unquote(rest), depth + 1)
        if bare in _WRAPPERS:
            text = _skip_wrapper(bare, rest)
            continue
        return f"{bare} {rest}".strip()


def _segments(action: str, depth: int = 0) -> list[str]:
    """Split a shell line into simple commands, including substitution payloads."""
    if depth > 4:
        return [action.strip()] if action.strip() else []
    out: list[str] = []
    cur: list[str] = []
    quote = ""
    i = 0
    n = len(action)

    def flush() -> None:
        text = "".join(cur).strip()
        if text:
            out.append(text)
        cur.clear()

    while i < n:
        c = action[i]
        # Command substitution is an action too, even inside double quotes.
        if c in "`$" and quote != "'":
            if c == "`":
                end = action.find("`", i + 1)
                if end != -1:
                    out.extend(_segments(action[i + 1:end], depth + 1))
                    cur.append(" ")
                    i = end + 1
                    continue
            elif i + 1 < n and action[i + 1] == "(":
                j = i + 2
                nesting = 1
                inner_quote = ""
                while j < n:
                    d = action[j]
                    if inner_quote:
                        if d == "\\" and inner_quote == '"':
                            j += 2
                            continue
                        if d == inner_quote:
                            inner_quote = ""
                    elif d in "'\"":
                        inner_quote = d
                    elif d == "(":
                        nesting += 1
                    elif d == ")":
                        nesting -= 1
                        if nesting == 0:
                            break
                    j += 1
                if j < n:
                    out.extend(_segments(action[i + 2:j], depth + 1))
                    cur.append(" ")
                    i = j + 1
                    continue
        if quote:
            cur.append(c)
            if c == "\\" and quote == '"' and i + 1 < n:
                cur.append(action[i + 1])
                i += 2
                continue
            if c == quote:
                quote = ""
            i += 1
            continue
        if c in "'\"":
            quote = c
            cur.append(c)
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            cur.append(c)
            cur.append(action[i + 1])
            i += 2
            continue
        if c in ";&|\n":
            # ``2>&1``, ``&>`` are redirections, not control operators.
            if c == "&" and i > 0 and action[i - 1] in "<>":
                cur.append(c)
                i += 1
                continue
            if c == "&" and i + 1 < n and action[i + 1] == ">":
                cur.append(c)
                i += 1
                continue
            if c in "&|" and i + 1 < n and action[i + 1] == c:
                i += 1
            flush()
            i += 1
            continue
        cur.append(c)
        i += 1
    flush()
    return out


# ── verb classification ────────────────────────────────────────────────────────


def _first(rest: str) -> str:
    return _take_word(rest)[0]


# Global flags that precede a tool's subcommand and consume the next token.
_TOOL_VALUE_FLAGS = frozenset({
    "-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
    "-R", "--repo", "--hostname", "--prefix", "--cwd", "--dir", "--context",
    "-H", "--config", "--manifest-path", "--target-dir",
})


def _skip_leading_flags(rest: str) -> str:
    """``git -C repo push`` → ``push``; ``pnpm -r publish`` → ``publish``."""
    text = rest
    while True:
        word, tail = _take_word(text)
        if not word or not word.startswith("-"):
            return text
        text = tail
        if word in _TOOL_VALUE_FLAGS:
            _, text = _take_word(text)


def _remote_target(word: str) -> bool:
    """``host:path`` (rsync/scp) rather than a local ``a:b`` filename."""
    if ":" not in word or word.startswith(("/", "./", "../")):
        return False
    host = word.split(":", 1)[0]
    return bool(host) and "/" not in host and not host.startswith("-")


def _git_class(rest: str) -> str | None:
    words = _skip_leading_flags(rest).split()
    if not words:
        return None
    sub, args = words[0], words[1:]
    if sub == "push":
        force = any(
            w == "-f"
            or w.startswith("--force")
            or (w.startswith("-") and not w.startswith("--") and "f" in w[1:])
            for w in args
        )
        return IRREVERSIBLE if force else PUBLISH
    if sub == "reset":
        return IRREVERSIBLE if "--hard" in args else None
    if sub == "clean":
        short = "".join(w[1:] for w in args if w.startswith("-") and not w.startswith("--"))
        if "--force" in args or ("f" in short and ("d" in short or "x" in short)):
            return IRREVERSIBLE
        return REVERSIBLE
    if sub in ("filter-branch", "filter-repo"):
        return IRREVERSIBLE
    if sub == "send-email":
        return PUBLISH
    if sub == "branch" and "-D" in args:
        return IRREVERSIBLE
    return None


def _gh_class(rest: str) -> str | None:
    words = _skip_leading_flags(rest).split()
    if not words:
        return None
    sub = words[0]
    second = words[1] if len(words) > 1 else ""
    if sub == "pr" and second == "merge":
        return PUBLISH
    if sub == "release" and second in ("create", "delete", "edit", "upload"):
        return PUBLISH
    if sub == "issue" and second in ("create", "close", "comment", "edit", "delete"):
        return PUBLISH
    if sub == "repo" and second == "delete":
        return IRREVERSIBLE
    if sub == "api":
        method = ""
        for index, word in enumerate(words[1:], 1):
            if word in ("-X", "--method") and index + 1 < len(words):
                method = words[index + 1].upper()
            elif word.startswith("--method="):
                method = word.split("=", 1)[1].upper()
            elif word in ("-f", "--field", "-F", "--raw-field", "--input"):
                return PUBLISH
        return PUBLISH if method and method not in ("GET", "HEAD") else REVERSIBLE
    return None


def _http_class(rest: str) -> str:
    words = rest.split()
    method = ""
    index = 0
    while index < len(words):
        word = words[index]
        if word in ("-X", "--request") and index + 1 < len(words):
            method = words[index + 1].upper()
            index += 2
            continue
        if word.startswith("--request="):
            method = word.split("=", 1)[1].upper()
        elif word.startswith("--method="):
            method = word.split("=", 1)[1].upper()
        elif word.startswith("-X") and len(word) > 2:
            method = word[2:].upper()
        if word in _HTTP_BODY_FLAGS or word.startswith("--data") or word.startswith("--post"):
            return PUBLISH
        index += 1
    return PUBLISH if method and method not in ("GET", "HEAD", "OPTIONS") else REVERSIBLE


def _sql_class(rest: str) -> str | None:
    low = rest.lower()
    return IRREVERSIBLE if any(k in low for k in _SQL_DESTRUCTIVE) else None


def _classify_verb(verb: str, rest: str, text: str) -> str | None:
    """A verdict for verbs we know structurally, else ``None`` (fall through)."""
    if not verb:
        return None
    if verb in _DESTRUCTIVE_VERBS:
        if verb in ("kill", "killall", "pkill") and "-0" in rest.split():
            return REVERSIBLE  # signal 0 is a probe, not a kill
        return IRREVERSIBLE
    if verb.startswith("mkfs"):
        return IRREVERSIBLE
    if verb == "crontab":
        return IRREVERSIBLE if "-r" in rest.split() else None
    if verb == "chmod" and "-R" in rest.split() and any(
        w in ("000", "0000") for w in rest.split()
    ):
        return IRREVERSIBLE
    if verb == "systemctl" and _first(rest) in (
        "poweroff", "reboot", "halt", "kexec", "suspend", "hibernate",
    ):
        return IRREVERSIBLE
    if verb == "find":
        words = rest.split()
        if "-delete" in words:
            return IRREVERSIBLE
        if "-exec" in words:
            index = words.index("-exec")
            if index + 1 < len(words) and _basename(words[index + 1]) in (
                "rm", "shred", "unlink", "wipefs",
            ):
                return IRREVERSIBLE
        return None
    if verb == "git":
        return _git_class(rest)
    if verb == "gh":
        return _gh_class(rest)
    if verb in ("curl", "wget"):
        return _http_class(rest)
    if verb in ("psql", "mysql", "mariadb", "sqlite3", "clickhouse-client", "duckdb"):
        return _sql_class(rest)
    if verb in ("npm", "pnpm", "yarn", "bun"):
        args = _skip_leading_flags(rest)
        return PUBLISH if _first(args) in ("publish", "unpublish", "deprecate") else None
    if verb == "cargo":
        return PUBLISH if _first(_skip_leading_flags(rest)) in ("publish", "yank") else None
    if verb in ("poetry", "twine", "flit", "hatch"):
        return PUBLISH if any(
            w in ("publish", "upload") for w in _skip_leading_flags(rest).split()
        ) else None
    if verb in ("docker", "podman", "nerdctl"):
        return PUBLISH if _first(_skip_leading_flags(rest)) == "push" else None
    if verb in ("scp", "sftp"):
        return PUBLISH
    if verb == "rsync":
        words = rest.split()
        if any(w == "--delete" or w.startswith("--delete-") for w in words):
            return IRREVERSIBLE
        return PUBLISH if any(_remote_target(w) for w in words) else None
    return None


def _classify_simple(text: str) -> str:
    normalized = _normalize(text)
    if not normalized:
        return REVERSIBLE
    word, rest = _take_word(normalized)
    verdict = _classify_verb(_basename(word), rest, normalized)
    if verdict is not None:
        return verdict
    upper = normalized.upper()
    if upper.startswith(("DROP ", "TRUNCATE ", "DELETE ", "ALTER ", "GRANT ", "REVOKE ")):
        return IRREVERSIBLE
    return REVERSIBLE


def classify(action: str, deny: tuple[str, ...] = ()) -> str:
    """Python implementation of the Rust engine.

    Deny patterns still match anywhere (broad on purpose: ``echo rm -rf``
    lookalikes are a hard block, not a classification question).
    """
    for pattern in deny:
        if pattern and pattern in action:
            return DENIED
    worst = _RANK[REVERSIBLE]
    for segment in _segments(action):
        worst = max(worst, _RANK[_classify_simple(segment)])
        if worst == _RANK[IRREVERSIBLE]:
            break
    return _BY_RANK[worst]


class _Engine:
    """ctypes binding to the Rust engine, when it is built."""

    def __init__(self, lib: ctypes.CDLL) -> None:
        self._lib = lib
        self._lib.raphael_govern_classify.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        self._lib.raphael_govern_classify.restype = ctypes.c_int32
        self._verdicts = {0: REVERSIBLE, 1: IRREVERSIBLE, 2: PUBLISH, 3: DENIED}

    def classify(self, action: str, deny: tuple[str, ...]) -> str:
        # ASCII-safe on purpose: the engine is byte-oriented and every rule is ASCII.
        raw = self._lib.raphael_govern_classify(
            action.encode("utf-8", "surrogateescape"),
            "\n".join(deny).encode("utf-8", "surrogateescape"),
        )
        return self._verdicts.get(int(raw), IRREVERSIBLE)


def _raphael_home() -> Path | None:
    """The active profile home, through the harness resolver.

    ``Path.home()/".raphael"`` is wrong twice over: it ignores a profile override and
    it touches the user's real home during a test run (tests/home_io_guard.py
    refuses that). ``None`` when the harness is not importable yet.
    """
    try:
        from raphael_constants import get_raphael_home

        return Path(get_raphael_home())
    except Exception:
        explicit = os.environ.get("RAPHAEL_HOME")
        return Path(explicit) if explicit else None


def _candidate_paths() -> list[Path]:
    root = Path(__file__).resolve().parent.parent
    out: list[Path] = []
    home = _raphael_home()
    if home is not None:
        out.append(home / "native")
    for profile in ("release", "debug"):
        out.append(root / "native" / "governance-engine" / "target" / profile)
    return out


_engine: _Engine | None | bool = None


def _load_engine() -> _Engine | None:
    global _engine
    if _engine is not None:
        return _engine or None
    for directory in _candidate_paths():
        for name in _LIB_NAMES:
            path = directory / name
            if not path.is_file():
                continue
            try:
                _engine = _Engine(ctypes.CDLL(str(path)))
                logger.debug("governance: Rust engine loaded from %s", path)
                return _engine
            except (OSError, AttributeError) as exc:
                logger.debug("governance: %s unusable (%s)", path, exc)
    _engine = False
    return None


def engine_backend() -> str:
    """``rust`` when the compiled engine is in use, ``python`` otherwise."""
    return "rust" if _load_engine() is not None else "python"


def verdict(action: str, deny: tuple[str, ...] = ()) -> str:
    """Classify *action*; never raises, never returns anything but a known verdict."""
    engine = _load_engine()
    try:
        result = engine.classify(action, deny) if engine else classify(action, deny)
    except Exception:
        logger.debug("governance: engine failed, using Python fallback", exc_info=True)
        result = classify(action, deny)
    return result if result in _VERDICTS else IRREVERSIBLE


def needs_consent(action: str, deny: tuple[str, ...] = ()) -> bool:
    return verdict(action, deny) != REVERSIBLE


def is_denied(action: str, deny: tuple[str, ...] = ()) -> bool:
    return verdict(action, deny) == DENIED
