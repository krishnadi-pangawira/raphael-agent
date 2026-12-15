# Relocating Raphael Home (or just skills/memory) to Another Disk

Raphael resolves its state directories at runtime from the profile home, so a **symlink** or a **`RAPHAEL_HOME` change** relocates them cleanly. Nothing in the skills or memory subsystem hardcodes an absolute home path.

## What resolves from where

- `skills/`   → `get_raphael_home() / "skills"` (loading AND creation)
- `memories/` → `get_raphael_home() / "memories"` (`MEMORY.md` / `USER.md`)
- `config.yaml`, `.env`, `state.db`, `sessions/`, `cron/`, `logs/`, `auth.json` → all under `get_raphael_home()`
- `get_raphael_home()` honors `$RAPHAEL_HOME` (default `~/.raphael`). Profiles use `~/.raphael/profiles/<name>/`.

**Size the problem before moving anything** — moving only skills/memory rarely fixes a full disk:
```bash
du -sh ~/.raphael/* | sort -h   # the bulk is tools/, installs/, cache/, raphael-agent/ source
```
Skills + memory are typically a few tens of MB; `tools/`+`installs/`+`cache/`+`raphael-agent/` are gigabytes. Say this plainly instead of implying a skills/memory move will free meaningful space.

## Option A — symlink skills and memories only

```bash
mkdir -p /target/raphael/skills /target/raphael/memories
mv ~/.raphael/skills/*   /target/raphael/skills/
mv ~/.raphael/memories/* /target/raphael/memories/ 2>/dev/null   # may be empty
rmdir ~/.raphael/skills ~/.raphael/memories
ln -s /target/raphael/skills   ~/.raphael/skills
ln -s /target/raphael/memories ~/.raphael/memories
```
Writes through the symlink land on the target disk: `skill_manage` and the memory tool both write to `get_raphael_home()/skills`|`/memories`, which follows the link.

## Option B — relocate the whole home

Stop the gateway first so nothing holds the SQLite WAL or the `.lock` files, then copy, swap, symlink, restart:
```bash
systemctl --user stop raphael-gateway
cp -a ~/.raphael /target/raphael
mv ~/.raphael ~/.raphael.bak        # keep until verified
ln -s /target/raphael ~/.raphael
systemctl --user start raphael-gateway
```
Keep `.raphael.bak` until a session starts cleanly, then delete it. A "rotational disk slows session start" tradeoff applies to Option B only (source + tools move too).

Permanent, symlink-free alternative: export `RAPHAEL_HOME=/target/raphael` in whatever launches Raphael, and add `Environment=RAPHAEL_HOME=/target/raphael` to the gateway's systemd unit.

## Pitfall: `skills.external_dirs` is READ-ONLY — never use it to relocate skills

External dirs are read-only by design: local skills take precedence on name collision, and **skill creation always writes to `get_raphael_home()/skills/`**. Use `external_dirs` to *share* skills across agents/tools, never to make skill writes land on another disk. For writable relocation, use a symlink or `RAPHAEL_HOME`.

Also: `skills.external_dirs` has **no `raphael config set` support** — edit it directly in `config.yaml` (expands `~` and `${VAR}`).

## Verify after moving

```bash
readlink -f ~/.raphael/skills ~/.raphael/memories   # both must resolve onto the target disk
raphael doctor
```
Restart any running gateway/desktop/CLI session so it re-resolves paths. An fstab entry with `defaults` auto-mounts at boot, so the symlink survives reboots; a non-fstab/manual mount does not — verify before promising persistence.
## Relocating a copied venv

`cp -a` a venv and its `bin/python*` symlinks still point at the old base interpreter, as does `pyvenv.cfg`'s `home`. Relink `bin/python`, `bin/python3`, `bin/python3.14` to `<new RAPHAEL_HOME>/tools/python-*/bin/python3.14`, rewrite `home`, confirm with `readlink -f <venv>/bin/python3`.

Before deleting the old tree, run `ls -l /proc/*/exe | grep <old tree>`: a process started under the old base keeps working off deleted inodes, then dies on its next lazy stdlib import. `__pycache__` from a moved venv is safe to delete; stale `.pyc` paths are harmless, relinked interpreters are not.
