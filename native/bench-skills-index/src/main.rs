// Spike: native skills-index scan (walk tree, read first 8KB of each *.md, extract
// frontmatter name/description) — the per-session hot path identified in the bloat audit.
// stdlib only; mirrors bench.py exactly for a fair native-vs-Python comparison.
use std::fs;
use std::path::{Path, PathBuf};
use std::time::Instant;

fn collect_md(dir: &Path, out: &mut Vec<PathBuf>) {
    if let Ok(rd) = fs::read_dir(dir) {
        for e in rd.flatten() {
            let p = e.path();
            if p.is_dir() {
                collect_md(&p, out);
            } else if p.extension().map_or(false, |x| x == "md") {
                out.push(p);
            }
        }
    }
}

fn frontmatter(path: &Path) -> Option<(String, String)> {
    let data = fs::read(path).ok()?;
    let head = &data[..data.len().min(8192)];
    let s = String::from_utf8_lossy(head);
    let mut lines = s.lines();
    if lines.next()? != "---" {
        return None;
    }
    let mut name = String::new();
    let mut desc = String::new();
    for l in lines {
        if l.starts_with("---") {
            break;
        }
        if let Some(v) = l.strip_prefix("name:") {
            name = v.trim().to_string();
        } else if let Some(v) = l.strip_prefix("description:") {
            desc = v.trim().to_string();
        }
    }
    Some((name, desc))
}

fn main() {
    let root = std::env::args().nth(1).expect("usage: bench <skills-dir>");
    let t0 = Instant::now();
    let mut files = Vec::new();
    collect_md(Path::new(&root), &mut files);
    let mut n = 0usize;
    let mut bytes = 0usize;
    for f in &files {
        if let Some(_) = frontmatter(f) {
            n += 1;
        }
        bytes += fs::metadata(f).map(|m| m.len() as usize).unwrap_or(0);
    }
    let dt = t0.elapsed();
    let hwm = fs::read_to_string("/proc/self/status")
        .ok()
        .and_then(|s| s.lines().find(|l| l.starts_with("VmHWM:")).map(String::from))
        .unwrap_or_default();
    println!(
        "native: files={} indexed={} scanned_bytes={} elapsed_ms={:.1} peak_rss={}",
        files.len(),
        n,
        bytes,
        dt.as_secs_f64() * 1000.0,
        hwm.split_whitespace().nth(1).unwrap_or("?"),
    );
}
