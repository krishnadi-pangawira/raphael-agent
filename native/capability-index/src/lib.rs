//! Capability index — what the harness can actually do, in one scan.
//!
//! The live Raphael harness spreads its capabilities over four surfaces: skills
//! (`SKILL.md` trees), plugins (directories), MCP servers (config.yaml) and
//! connectors/toolsets (config.yaml). The desktop app shows them as separate
//! pages; the native shell needs the same inventory as data it can render and
//! search without a browser.
//!
//! Scope: READ ONLY. Nothing here installs, enables or mutates a capability —
//! that stays a harness command so the narrow-waist invariant holds.
//!
//! Dependencies: stdlib + serde. The YAML handling is a deliberate mini-parser
//! for the two-level blocks this index needs (see `parse_two_level_block`).

use serde::Serialize;
use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::Instant;

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct SkillEntry {
    pub name: String,
    pub description: String,
    pub category: String,
    pub path: String,
    pub bytes: u64,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct PluginEntry {
    pub name: String,
    pub path: String,
    pub enabled: bool,
    pub kind: String,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct McpEntry {
    pub name: String,
    pub transport: String,
    pub target: String,
    pub enabled: bool,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct ConnectorEntry {
    pub name: String,
    pub platform: String,
    pub toolsets: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Default, PartialEq)]
pub struct CapabilityIndex {
    pub skills: Vec<SkillEntry>,
    pub plugins: Vec<PluginEntry>,
    pub mcp_servers: Vec<McpEntry>,
    pub connectors: Vec<ConnectorEntry>,
    pub scanned_ms: f64,
}

impl CapabilityIndex {
    pub fn total(&self) -> usize {
        self.skills.len() + self.plugins.len() + self.mcp_servers.len() + self.connectors.len()
    }
}

/// Read `name:` / `description:` from a SKILL.md frontmatter block.
/// Only the first 8KB is read (the frontmatter never lives deeper).
pub fn frontmatter(path: &Path) -> Option<(String, String)> {
    let data = fs::read(path).ok()?;
    let head = String::from_utf8_lossy(&data[..data.len().min(8192)]).to_string();
    let mut lines = head.lines();
    if lines.next()?.trim() != "---" {
        return None;
    }
    let mut name = String::new();
    let mut desc = String::new();
    for l in lines {
        if l.trim() == "---" {
            break;
        }
        if let Some(v) = l.strip_prefix("name:") {
            name = v.trim().trim_matches('"').trim_matches('\'').to_string();
        } else if let Some(v) = l.strip_prefix("description:") {
            desc = v.trim().trim_matches('"').trim_matches('\'').to_string();
        }
    }
    if name.is_empty() {
        return None;
    }
    Some((name, desc))
}

/// Index every SKILL.md under `root`. Category = the directory above the skill
/// folder (mirrors the harness's skill taxonomy).
pub fn index_skills(root: &Path) -> Vec<SkillEntry> {
    let mut out = vec![];
    let mut stack = vec![root.to_path_buf()];
    while let Some(dir) = stack.pop() {
        let rd = match fs::read_dir(&dir) {
            Ok(r) => r,
            Err(_) => continue,
        };
        for e in rd.flatten() {
            let p = e.path();
            let name = e.file_name().to_string_lossy().to_string();
            if p.is_dir() {
                // skip hidden and cache dirs — they never hold skills
                if name.starts_with('.') || name == "node_modules" || name == "target" {
                    continue;
                }
                stack.push(p);
            } else if name == "SKILL.md" {
                if let Some((sname, desc)) = frontmatter(&p) {
                    let category = dir
                        .parent()
                        .and_then(|c| c.file_name())
                        .map(|c| c.to_string_lossy().to_string())
                        .unwrap_or_default();
                    let bytes = fs::metadata(&p).map(|m| m.len()).unwrap_or(0);
                    out.push(SkillEntry {
                        name: sname,
                        description: desc,
                        category,
                        path: p.to_string_lossy().to_string(),
                        bytes,
                    });
                }
            }
        }
    }
    out.sort_by(|a, b| a.name.cmp(&b.name));
    out
}

/// Index plugin directories: `~/.raphael/plugins/*` (user) and
/// `~/.raphael/desktop-plugins/*` (desktop). `enabled` comes from the config's
/// `plugins.enabled` / `plugins.disabled` lists when present.
pub fn index_plugins(home: &Path, enabled: &[String], disabled: &[String]) -> Vec<PluginEntry> {
    index_plugins_with(home, enabled, disabled, &[])
}

/// Same as `index_plugins`, plus extra plugin roots (e.g. the harness repo's
/// built-in `plugins/` tree, which is not inside the user's home).
pub fn index_plugins_with(
    home: &Path,
    enabled: &[String],
    disabled: &[String],
    extra_roots: &[PathBuf],
) -> Vec<PluginEntry> {
    let mut out = vec![];
    let mut roots: Vec<(PathBuf, &str)> = vec![
        (home.join("plugins"), "plugin"),
        (home.join("desktop-plugins"), "desktop-plugin"),
    ];
    for r in extra_roots {
        roots.push((r.clone(), "builtin-plugin"));
    }
    for (base, kind) in roots {
        let rd = match fs::read_dir(&base) {
            Ok(r) => r,
            Err(_) => continue,
        };
        for e in rd.flatten() {
            if !e.path().is_dir() {
                continue;
            }
            let name = e.file_name().to_string_lossy().to_string();
            if name.starts_with('.') || name == "__pycache__" {
                continue;
            }
            let is_enabled = if enabled.iter().any(|p| p == &name || p.ends_with(&format!("/{name}"))) {
                true
            } else if disabled.iter().any(|p| p == &name || p.ends_with(&format!("/{name}"))) {
                false
            } else {
                true
            };
            out.push(PluginEntry {
                name,
                path: e.path().to_string_lossy().to_string(),
                enabled: is_enabled,
                kind: kind.to_string(),
            });
        }
    }
    out.sort_by(|a, b| a.name.cmp(&b.name));
    out
}

/// Parse a two-level YAML block: `block:` then `  name:` then `    key: value`.
///
/// Deliberately minimal: the index only needs name → key/value maps for
/// `mcp_servers` and `platform_toolsets`. ponytail: no full YAML parser —
/// upgrade path is a real YAML crate if nested lists are ever needed.
pub fn parse_two_level_block(text: &str, block: &str) -> BTreeMap<String, BTreeMap<String, String>> {
    let mut out: BTreeMap<String, BTreeMap<String, String>> = BTreeMap::new();
    let mut in_block = false;
    let mut current: Option<String> = None;
    for line in text.lines() {
        if line.trim().is_empty() || line.trim_start().starts_with('#') {
            continue;
        }
        let indent = line.len() - line.trim_start().len();
        let trimmed = line.trim();
        if indent == 0 {
            in_block = trimmed.starts_with(&format!("{block}:"));
            current = None;
            continue;
        }
        if !in_block {
            continue;
        }
        if indent == 2 {
            let name = trimmed.trim_end_matches(':').to_string();
            if name.is_empty() {
                current = None;
            } else {
                out.entry(name.clone()).or_default();
                current = Some(name);
            }
        } else if indent >= 4 {
            if let Some(cur) = &current {
                if let Some((k, v)) = trimmed.split_once(':') {
                    out.entry(cur.clone())
                        .or_default()
                        .insert(k.trim().to_string(), v.trim().trim_matches('"').to_string());
                }
            }
        }
    }
    out
}

/// MCP servers from the config's `mcp_servers:` block.
pub fn index_mcp(config_text: &str) -> Vec<McpEntry> {
    let block = parse_two_level_block(config_text, "mcp_servers");
    let mut out: Vec<McpEntry> = block
        .into_iter()
        .map(|(name, kv)| {
            let (transport, target) = if let Some(cmd) = kv.get("command") {
                ("stdio".to_string(), cmd.clone())
            } else if let Some(url) = kv.get("url") {
                ("http".to_string(), url.clone())
            } else {
                ("unknown".to_string(), String::new())
            };
            McpEntry {
                name,
                transport,
                target,
                enabled: kv.get("enabled").map(|v| v == "true").unwrap_or(true),
            }
        })
        .collect();
    out.sort_by(|a, b| a.name.cmp(&b.name));
    out
}

/// Parse a one-level YAML block whose values are inline lists:
/// `block:` then `  name: [a, b]`.
pub fn parse_inline_list_block(text: &str, block: &str) -> BTreeMap<String, Vec<String>> {
    let mut out = BTreeMap::new();
    let mut in_block = false;
    for line in text.lines() {
        if line.trim().is_empty() || line.trim_start().starts_with('#') {
            continue;
        }
        let indent = line.len() - line.trim_start().len();
        let trimmed = line.trim();
        if indent == 0 {
            in_block = trimmed.starts_with(&format!("{block}:"));
            continue;
        }
        if !in_block || indent != 2 {
            continue;
        }
        if let Some((k, v)) = trimmed.split_once(':') {
            let items: Vec<String> = v
                .trim()
                .trim_start_matches('[')
                .trim_end_matches(']')
                .split(',')
                .map(|s| s.trim().trim_matches('"').to_string())
                .filter(|s| !s.is_empty())
                .collect();
            out.insert(k.trim().to_string(), items);
        }
    }
    out
}

/// Connectors = platform toolsets (`platform_toolsets:` block): each platform
/// with the toolsets it can reach.
pub fn index_connectors(config_text: &str) -> Vec<ConnectorEntry> {
    let mut out: Vec<ConnectorEntry> = parse_inline_list_block(config_text, "platform_toolsets")
        .into_iter()
        .map(|(platform, toolsets)| ConnectorEntry {
            name: platform.clone(),
            platform,
            toolsets,
        })
        .collect();
    out.sort_by(|a, b| a.name.cmp(&b.name));
    out
}

/// Build the full index for a Raphael home directory.
pub fn build_index(home: &Path) -> CapabilityIndex {
    build_index_with(home, &[])
}

/// Full index with extra plugin roots (built-in plugin trees outside the home).
pub fn build_index_with(home: &Path, extra_plugin_roots: &[PathBuf]) -> CapabilityIndex {
    let t0 = Instant::now();
    let config_text = fs::read_to_string(home.join("config.yaml")).unwrap_or_default();
    let enabled = config_list(&config_text, "plugins", "enabled");
    let disabled = config_list(&config_text, "plugins", "disabled");
    let index = CapabilityIndex {
        skills: index_skills(&home.join("skills")),
        plugins: index_plugins_with(home, &enabled, &disabled, extra_plugin_roots),
        mcp_servers: index_mcp(&config_text),
        connectors: index_connectors(&config_text),
        scanned_ms: t0.elapsed().as_secs_f64() * 1000.0,
    };
    index
}

/// Read a list value from a two-level block (`plugins.enabled: [a, b]`).
fn config_list(config_text: &str, block: &str, key: &str) -> Vec<String> {
    let mut out = vec![];
    let mut in_block = false;
    for line in config_text.lines() {
        if line.trim().is_empty() {
            continue;
        }
        let indent = line.len() - line.trim_start().len();
        let trimmed = line.trim();
        if indent == 0 {
            in_block = trimmed.starts_with(&format!("{block}:"));
            continue;
        }
        if !in_block {
            continue;
        }
        if let Some(v) = trimmed.strip_prefix(&format!("{key}:")) {
            let v = v.trim().trim_start_matches('[').trim_end_matches(']');
            out = v
                .split(',')
                .map(|s| s.trim().trim_matches('"').to_string())
                .filter(|s| !s.is_empty())
                .collect();
        }
    }
    out
}

/// Bytes the agent-facing skills catalog costs: one `name — description`
/// line per skill plus per-line overhead. This is the progressive-disclosure
/// surface (only names + descriptions enter the context, never the bodies).
pub fn catalog_bytes(index: &CapabilityIndex) -> usize {
    index
        .skills
        .iter()
        .map(|s| s.name.len() + s.description.len() + 16)
        .sum()
}

/// Filter an index by a free-text query (matches name, description, category).
pub fn filter(index: &CapabilityIndex, query: &str) -> CapabilityIndex {
    let q = query.trim().to_lowercase();
    if q.is_empty() {
        return index.clone();
    }
    let hit = |fields: &[String]| fields.iter().any(|f| f.to_lowercase().contains(&q));
    CapabilityIndex {
        skills: index
            .skills
            .iter()
            .filter(|s| hit(&[s.name.clone(), s.description.clone(), s.category.clone()]))
            .cloned()
            .collect(),
        plugins: index
            .plugins
            .iter()
            .filter(|p| hit(&[p.name.clone(), p.kind.clone()]))
            .cloned()
            .collect(),
        mcp_servers: index
            .mcp_servers
            .iter()
            .filter(|m| hit(&[m.name.clone(), m.transport.clone(), m.target.clone()]))
            .cloned()
            .collect(),
        connectors: index
            .connectors
            .iter()
            .filter(|c| hit(&[c.name.clone()]))
            .cloned()
            .collect(),
        scanned_ms: index.scanned_ms,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture_home() -> tempfile::TempDir {
        let dir = tempfile::tempdir().unwrap();
        let home = dir.path();
        let skill = home.join("skills/productivity/loop-pro");
        std::fs::create_dir_all(&skill).unwrap();
        std::fs::write(
            skill.join("SKILL.md"),
            "---\nname: loop-pro\ndescription: Runs an audit fix verify loop\n---\n\nbody\n",
        )
        .unwrap();
        let plugin = home.join("plugins/raphael-achievements");
        std::fs::create_dir_all(&plugin).unwrap();
        std::fs::write(plugin.join("__init__.py"), "").unwrap();
        std::fs::write(
            home.join("config.yaml"),
            "model:\n  default: x\nmcp_servers:\n  duckbrain:\n    command: /usr/bin/duckbrain\n    enabled: true\n  context7:\n    url: https://mcp.context7.com/mcp\n    enabled: false\nplugins:\n  enabled: [\"raphael-achievements\"]\n  disabled: []\nplatform_toolsets:\n  cli: [skills, terminal, file]\n  telegram: [skills, browser]\n",
        )
        .unwrap();
        dir
    }

    #[test]
    fn index_skills_reads_frontmatter() {
        let dir = fixture_home();
        let skills = index_skills(&dir.path().join("skills"));
        assert_eq!(skills.len(), 1);
        assert_eq!(skills[0].name, "loop-pro");
        assert_eq!(skills[0].category, "productivity");
        assert!(skills[0].description.contains("audit"));
    }

    #[test]
    fn index_plugins_reads_enabled_lists() {
        let dir = fixture_home();
        let plugins = index_plugins(dir.path(), &["raphael-achievements".to_string()], &[]);
        assert_eq!(plugins.len(), 1);
        assert_eq!(plugins[0].name, "raphael-achievements");
        assert!(plugins[0].enabled);
    }

    #[test]
    fn index_mcp_covers_both_transports() {
        let dir = fixture_home();
        let text = std::fs::read_to_string(dir.path().join("config.yaml")).unwrap();
        let mcp = index_mcp(&text);
        assert_eq!(mcp.len(), 2);
        assert_eq!(mcp[0].name, "context7");
        assert_eq!(mcp[0].transport, "http");
        assert!(!mcp[0].enabled);
        assert_eq!(mcp[1].name, "duckbrain");
        assert_eq!(mcp[1].transport, "stdio");
        assert!(mcp[1].enabled);
    }

    #[test]
    fn index_connectors_parses_toolsets() {
        let dir = fixture_home();
        let text = std::fs::read_to_string(dir.path().join("config.yaml")).unwrap();
        let conns = index_connectors(&text);
        assert_eq!(conns.len(), 2);
        assert_eq!(conns[0].name, "cli");
        assert_eq!(conns[0].toolsets, vec!["skills", "terminal", "file"]);
    }

    #[test]
    fn build_index_and_filter_work_together() {
        let dir = fixture_home();
        let index = build_index(dir.path());
        assert_eq!(index.skills.len(), 1);
        assert_eq!(index.plugins.len(), 1);
        assert_eq!(index.mcp_servers.len(), 2);
        assert_eq!(index.connectors.len(), 2);
        assert_eq!(index.total(), 6);
        let filtered = filter(&index, "loop");
        assert_eq!(filtered.skills.len(), 1);
        assert_eq!(filtered.plugins.len(), 0);
        let by_server = filter(&index, "context7");
        assert_eq!(by_server.mcp_servers.len(), 1);
        assert_eq!(by_server.skills.len(), 0);
    }

    #[test]
    fn catalog_bytes_counts_name_description_lines() {
        let dir = fixture_home();
        let index = build_index(dir.path());
        // one skill: "loop-pro" (8) + "Runs an audit fix verify loop" (29) + 16
        assert_eq!(catalog_bytes(&index), 8 + 29 + 16);
        let empty = CapabilityIndex::default();
        assert_eq!(catalog_bytes(&empty), 0);
    }

    #[test]
    fn missing_home_yields_empty_index_without_panic() {
        let index = build_index(Path::new("/nonexistent/raphael-home"));
        assert_eq!(index.total(), 0);
    }
}
