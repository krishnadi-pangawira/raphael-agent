#!/usr/bin/env bash
# Raphael native verification suite.
#
# Re-runnable gate for native/: everything that can be built and tested offline
# must pass, every run. A crate whose dependencies are not in the local cargo
# registry is reported as SKIP with the reason instead of failing the gate — a
# source checkout with no network is a supported state, and the Python side
# falls back when a binary is absent.
#
# Usage: bash native/verify.sh   (from the repository root)
set -u
cd "$(dirname "$0")/.."
PASS=0; FAIL=0; SKIP=0
LOG_DIR="${TMPDIR:-/tmp}"

check() { # name, command...
  local name="$1"; shift
  if "$@" >"$LOG_DIR/raphael_verify_$name.log" 2>&1; then
    echo "PASS  $name"; PASS=$((PASS+1))
  else
    echo "FAIL  $name  (log: $LOG_DIR/raphael_verify_$name.log)"; FAIL=$((FAIL+1))
  fi
}

# Same as check(), but a crate that cannot be fetched offline is a SKIP: an
# offline checkout is supported, a broken test is not.
check_or_skip() { # name, skip-reason, command...
  local name="$1"; local reason="$2"; shift 2
  if "$@" >"$LOG_DIR/raphael_verify_$name.log" 2>&1; then
    echo "PASS  $name"; PASS=$((PASS+1))
  elif grep -q "attempting to make an HTTP request, but --offline was specified" \
       "$LOG_DIR/raphael_verify_$name.log"; then
    skip "$name" "$reason"
  else
    echo "FAIL  $name  (log: $LOG_DIR/raphael_verify_$name.log)"; FAIL=$((FAIL+1))
  fi
}

skip() { # name, reason
  echo "SKIP  $1  ($2)"; SKIP=$((SKIP+1))
}

# Offline-only cargo: never reach for the network, so a missing crate fails fast
# and the SKIP path is what the operator sees.
export CARGO_NET_OFFLINE="${CARGO_NET_OFFLINE:-true}"

# 1. governance engine — the approvals.mode: governance policy. Zero deps, so it
#    always builds; the cdylib is what raphael/governance.py loads through ctypes.
check governance_build cargo build --release --manifest-path native/governance-engine/Cargo.toml
check governance_tests cargo test  --release --manifest-path native/governance-engine/Cargo.toml
if [ -f native/governance-engine/target/release/libraphael_governance.so ]; then
  echo "PASS  governance_cdylib"; PASS=$((PASS+1))
else
  echo "FAIL  governance_cdylib  (libraphael_governance.so not produced)"; FAIL=$((FAIL+1))
fi

# 2. skills index — the Rust half of the skills scan (walk + frontmatter).
check skills_index_build cargo build --release --manifest-path native/skills-index/Cargo.toml
check skills_index_tests cargo test  --release --manifest-path native/skills-index/Cargo.toml

# 2b. spike benchmark: native must beat Python on latency AND memory. Needs a real
#     skills tree, so it is skipped on a machine without one.
check bench_build cargo build --release --manifest-path native/bench-skills-index/Cargo.toml
SKILLS_DIR="${SKILLS_DIR:-$HOME/.raphael/skills}"
if [ -d "$SKILLS_DIR" ]; then
  # warm-cache methodology: run each impl twice, measure the second run —
  # otherwise the first-run cold page cache biases against whoever goes first.
  BIN=native/bench-skills-index/target/release/bench-skills-index
  $BIN "$SKILLS_DIR" >/dev/null; N=$(bash -c "$BIN '$SKILLS_DIR' | grep -oP 'elapsed_ms=\\K[0-9.]+'")
  python3 native/bench-skills-index/bench.py "$SKILLS_DIR" >/dev/null; P=$(bash -c "python3 native/bench-skills-index/bench.py '$SKILLS_DIR' | grep -oP 'elapsed_ms=\\K[0-9.]+'")
  NR=$(bash -c "$BIN '$SKILLS_DIR' | grep -oP 'peak_rss=\\K[0-9]+'")
  PR=$(bash -c "python3 native/bench-skills-index/bench.py '$SKILLS_DIR' | grep -oP 'peak_rss=\\K[0-9]+'")
  if awk -v n="$N" -v p="$P" 'BEGIN{exit !(n < p)}' && awk -v n="$NR" -v p="$PR" 'BEGIN{exit !(n < p)}'; then
    echo "PASS  index_bench  (native ${N}ms/${NR}KB vs python ${P}ms/${PR}KB)"; PASS=$((PASS+1))
  else
    echo "FAIL  index_bench  (native ${N}ms/${NR}KB vs python ${P}ms/${PR}KB)"; FAIL=$((FAIL+1))
  fi
else
  skip index_bench "no skills dir at $SKILLS_DIR"
fi

# 3. capability index — read-only inventory (skills, plugins, MCP, connectors).
check capability_build cargo build --release --manifest-path native/capability-index/Cargo.toml
# Its tests pull tempfile, which is a dev-dependency: not every offline cache has it.
check_or_skip capability_tests "dev-dependencies not in the local registry (run with network)" \
  cargo test --release --manifest-path native/capability-index/Cargo.toml

# 5. Python wiring: the engines above must be reachable from the harness, and the
#    Python fallback must agree with the Rust policy (tests/raphael cross-checks it).
PY="${PYTHON:-python3}"
if "$PY" -c "import raphael" >"$LOG_DIR/raphael_verify_python_import.log" 2>&1; then
  echo "PASS  python_import"; PASS=$((PASS+1))
else
  echo "FAIL  python_import  (log: $LOG_DIR/raphael_verify_python_import.log)"; FAIL=$((FAIL+1))
fi

echo "-----"
echo "verify: $PASS passed, $FAIL failed, $SKIP skipped"
exit $([ "$FAIL" -eq 0 ] && echo 0 || echo 1)
