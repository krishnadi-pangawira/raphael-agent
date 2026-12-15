//! Native skills index — the mechanical half of the skills hot path.
//!
//! Every session that lists skills walks the skill trees, reads the head of each
//! ``SKILL.md`` and parses its frontmatter. That work is pure I/O plus string
//! handling, identical for every caller, and it is what the Python scanner spends
//! its time on. This binary does exactly that part and prints JSON.
//!
//! It deliberately does NOT decide anything: visibility (``platforms:`` /
//! ``environments:`` / ``requires_apps:``), disabled names, shadowing and
//! ``load_name`` resolution all stay in Python, where they can read config and
//! session context. Rust answers "what does the frontmatter say", Python answers
//! "is this skill offered" — the same narrow waist as ``capability-index``.
//!
//! Usage: ``skills-index <root> [<root> ...]``
//! Output: ``{"skills": [{path, root, name, description, platforms, environments,
//! requires_apps, tags}], "scanned_ms": f64}``

use serde::Serialize;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::Instant;

/// Mirrors ``agent.skill_utils.EXCLUDED_SKILL_DIRS`` — never scanned.
const EXCLUDED_DIRS: &[&str] = &[
    ".git",
    ".github",
    ".hub",
    ".archive",
    ".curator_backups",
    ".locks",
    ".raphael-dist",
    ".venv",
    "venv",
    "node_modules",
    "site-packages",
    "__pycache__",
    ".tox",
    ".nox",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
];

/// Progressive-disclosure dirs inside a skill package: loaded explicitly, never
/// standalone skills (``agent.skill_utils.SKILL_SUPPORT_DIRS``).
const SUPPORT_DIRS: &[&str] = &["references", "templates", "assets", "scripts"];

/// Python reads ``_read_skill_text(skill_md)[:4000]`` before parsing; a frontmatter
/// block longer than that was already truncated there, so stop at the same byte.
const HEAD_BYTES: usize = 4000;

#[derive(Debug, Serialize, Default)]
struct SkillHead {
    path: String,
    root: String,
    name: String,
    description: String,
    platforms: Vec<String>,
    environments: Vec<String>,
    requires_apps: Vec<String>,
    tags: Vec<String>,
    /// First non-heading body line: the Python scanner's fallback when
    /// ``description:`` is absent, so the two paths describe a skill identically.
    fallback_description: String,
}

fn collect(root: &Path, out: &mut Vec<PathBuf>) {
    // The Python scanner walks with ``followlinks=True``, so a symlinked category dir is
    // scanned like a real one. Follow symlinks here too, and track the canonical chain of
    // each branch: that stops a link cycle without dropping a directory reached twice
    // through different links (Python lists those skills twice as well).
    let mut stack: Vec<(PathBuf, Vec<PathBuf>)> = vec![(root.to_path_buf(), Vec::new())];
    while let Some((dir, mut ancestors)) = stack.pop() {
        let key = fs::canonicalize(&dir).unwrap_or_else(|_| dir.clone());
        if ancestors.contains(&key) {
            continue;
        }
        ancestors.push(key);
        let Ok(entries) = fs::read_dir(&dir) else {
            continue;
        };
        let mut has_skill_md = false;
        let mut children: Vec<PathBuf> = Vec::new();
        for entry in entries.flatten() {
            let path = entry.path();
            // ``fs::metadata`` follows symlinks (``DirEntry::metadata`` would not): a
            // symlinked category dir counts as a directory, a symlinked SKILL.md as a skill.
            let Ok(meta) = fs::metadata(&path) else { continue };
            if meta.is_dir() {
                children.push(path);
            } else if path.file_name().map_or(false, |n| n == "SKILL.md") {
                has_skill_md = true;
                out.push(path);
            }
        }
        for child in children {
            let Some(name) = child.file_name().and_then(|n| n.to_str()) else {
                continue;
            };
            if EXCLUDED_DIRS.contains(&name) {
                continue;
            }
            // A package's support dirs belong to that skill, not to the index.
            if has_skill_md && SUPPORT_DIRS.contains(&name) {
                continue;
            }
            stack.push((child, ancestors.clone()));
        }
    }
}

/// One frontmatter scalar/list value, unquoted. Handles the three shapes the
/// skill corpus uses: bare scalars, ``[a, b]`` inline lists, and ``- a`` blocks
/// (the caller passes the block lines in).
fn unquote(raw: &str) -> String {
    let v = raw.trim();
    if v.len() >= 2 {
        let bytes = v.as_bytes();
        let (first, last) = (bytes[0], bytes[v.len() - 1]);
        if (first == b'"' && last == b'"') || (first == b'\'' && last == b'\'') {
            return v[1..v.len() - 1].to_string();
        }
    }
    v.to_string()
}

fn inline_list(raw: &str) -> Option<Vec<String>> {
    let v = raw.trim();
    if !(v.starts_with('[') && v.ends_with(']')) {
        return None;
    }
    let inner = &v[1..v.len() - 1];
    Some(
        inner
            .split(',')
            .map(unquote)
            .filter(|s| !s.is_empty())
            .collect(),
    )
}

fn indented(line: &str) -> bool {
    line.starts_with(' ') || line.starts_with('\t')
}

/// Parse the head of a SKILL.md into the fields the Python scanner consumes.
///
/// A file without frontmatter is still a skill to the Python scanner: it keeps the
/// file, names it after its directory and takes the first body line as the
/// description. Mirroring that here is what makes the two scans interchangeable.
fn parse_head(text: &str) -> SkillHead {
    // `_read_skill_text` decodes utf-8-sig; a Notepad BOM must not hide the `---`.
    let text = text.strip_prefix('\u{feff}').unwrap_or(text);
    let mut lines = text.lines();
    if lines.next().map(str::trim_end) != Some("---") {
        return SkillHead {
            fallback_description: first_body_line(text.lines()),
            ..SkillHead::default()
        };
    }
    let mut head = SkillHead::default();
    let mut current_list: Option<&mut Vec<String>> = None;
    let mut closed = false;
    while let Some(line) = lines.next() {
        if line.trim_end() == "---" {
            closed = true;
            break;
        }
        if line.trim().is_empty() {
            continue;
        }
        let is_item = line.trim_start().starts_with("- ");
        if is_item {
            if let Some(list) = current_list.as_deref_mut() {
                list.push(unquote(line.trim_start()[2..].trim()));
            }
            continue;
        }
        // Any non-item, non-indented line ends the block list and starts a key.
        current_list = None;
        if indented(line) {
            continue; // nested maps (metadata:) are not part of the index
        }
        let Some((key, value)) = line.split_once(':') else {
            continue;
        };
        let key = key.trim();
        let value = value.trim();
        match key {
            "name" => head.name = unquote(value),
            "description" => head.description = unquote(value),
            "platforms" | "environments" | "requires_apps" | "tags" => {
                let list = match key {
                    "platforms" => &mut head.platforms,
                    "environments" => &mut head.environments,
                    "requires_apps" => &mut head.requires_apps,
                    _ => &mut head.tags,
                };
                if let Some(items) = inline_list(value) {
                    list.extend(items);
                } else if value.is_empty() {
                    current_list = Some(list);
                } else {
                    list.push(unquote(value));
                }
            }
            _ => {}
        }
    }
    if !closed {
        // No closing fence: `agent.skill_utils.parse_frontmatter` calls that "no
        // frontmatter" and keeps the whole file as the body, so nothing above is
        // real and the description comes from the first line of the raw text.
        return SkillHead {
            fallback_description: first_body_line(text.lines()),
            ..SkillHead::default()
        };
    }
    // Body starts after the closing delimiter; the first line that is neither
    // blank nor a heading is the description fallback.
    head.fallback_description = first_body_line(lines);
    head
}

fn first_body_line<'a>(lines: impl Iterator<Item = &'a str>) -> String {
    lines
        .map(str::trim)
        .find(|l| !l.is_empty() && !l.starts_with('#'))
        .unwrap_or("")
        .to_string()
}

fn main() {
    let roots: Vec<PathBuf> = std::env::args().skip(1).map(PathBuf::from).collect();
    if roots.is_empty() {
        eprintln!("usage: skills-index <skills-root> [<skills-root> ...]");
        std::process::exit(2);
    }
    let started = Instant::now();
    let mut skills: Vec<SkillHead> = Vec::new();
    for root in &roots {
        let mut files: Vec<PathBuf> = Vec::new();
        collect(root, &mut files);
        files.sort();
        for path in files {
            let Ok(bytes) = fs::read(&path) else { continue };
            let head = &bytes[..bytes.len().min(HEAD_BYTES)];
            let text = String::from_utf8_lossy(head);
            let mut parsed = parse_head(&text);
            if parsed.name.is_empty() {
                if let Some(parent) = path.parent().and_then(|p| p.file_name()) {
                    parsed.name = parent.to_string_lossy().into_owned();
                }
            }
            parsed.path = path.to_string_lossy().into_owned();
            parsed.root = root.to_string_lossy().into_owned();
            skills.push(parsed);
        }
    }
    let payload = serde_json::json!({
        "skills": skills,
        "scanned_ms": started.elapsed().as_secs_f64() * 1000.0,
    });
    println!("{}", payload);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn inline_and_block_lists() {
        let head = parse_head(
            "---\nname: demo\ndescription: \"Quoted: yes\"\nplatforms: [linux, macos]\n\
             environments:\n  - kanban\n  - docker\nmetadata:\n  raphael:\n    tags: [a, b]\n---\nbody\n",
        );
        assert_eq!(head.name, "demo");
        assert_eq!(head.description, "Quoted: yes");
        assert_eq!(head.platforms, ["linux", "macos"]);
        assert_eq!(head.environments, ["kanban", "docker"]);
        // metadata.raphael.tags is nested, so it is not the top-level tags field
        assert!(head.tags.is_empty());
    }

    #[test]
    fn body_fallback_description_skips_headings() {
        let head = parse_head("---\nname: demo\n---\n\n# Demo\n\nThe real summary.\n");
        assert_eq!(head.fallback_description, "The real summary.");
        let head = parse_head("---\nname: demo\ndescription: given\n---\n# Demo\nbody\n");
        assert_eq!(head.description, "given");
    }

    #[test]
    fn no_frontmatter_is_still_a_skill() {
        // The Python scanner keeps such a file (name = directory, description =
        // first body line), so dropping it here would change what skills exist.
        let head = parse_head("# just markdown\n\nA summary.\n");
        assert!(head.name.is_empty());
        assert_eq!(head.fallback_description, "A summary.");
    }

    #[test]
    fn unclosed_frontmatter_is_no_frontmatter() {
        // Python's parse_frontmatter needs a closing fence; without one the whole
        // file is body, so the declared name must NOT leak into the index.
        let head = parse_head("---\nname: half\ndescription: cut off");
        assert!(head.name.is_empty());
        assert_eq!(head.fallback_description, "---");
    }

    #[cfg(unix)]
    #[test]
    fn symlinked_category_dirs_are_scanned() {
        // The Python scanner walks with ``followlinks=True``: a symlinked category is a
        // category, so a skill behind one must appear in the index.
        let base = std::env::temp_dir().join(format!("skills-index-link-{}", std::process::id()));
        let _ = fs::remove_dir_all(&base);
        let skill = base.join("repo/linked/knowledge-brain");
        fs::create_dir_all(&skill).unwrap();
        fs::write(skill.join("SKILL.md"), "---\nname: knowledge-brain\n---\nbody\n").unwrap();
        let root = base.join("skills");
        fs::create_dir_all(&root).unwrap();
        std::os::unix::fs::symlink(base.join("repo/linked"), root.join("linked")).unwrap();

        let mut out = Vec::new();
        collect(&root, &mut out);

        assert_eq!(out.len(), 1);
        assert!(out[0].ends_with("linked/knowledge-brain/SKILL.md"));
        let _ = fs::remove_dir_all(&base);
    }

    #[cfg(unix)]
    #[test]
    fn symlink_cycles_terminate() {
        // followlinks=True can loop; the ancestor guard must break the cycle.
        let base = std::env::temp_dir().join(format!("skills-index-cycle-{}", std::process::id()));
        let _ = fs::remove_dir_all(&base);
        fs::create_dir_all(base.join("skills/a")).unwrap();
        fs::write(base.join("skills/a/SKILL.md"), "---\nname: a\n---\nbody\n").unwrap();
        std::os::unix::fs::symlink(base.join("skills"), base.join("skills/a/loop")).unwrap();

        let mut out = Vec::new();
        collect(&base.join("skills"), &mut out);

        assert_eq!(out.len(), 1);
        let _ = fs::remove_dir_all(&base);
    }
}
