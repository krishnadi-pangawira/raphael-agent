//! CLI wrapper: print the capability index as JSON.
//!
//! Usage: capability-index [raphael-home] [query]
use capability_index::{build_index_with, filter};
use std::path::PathBuf;

fn main() {
    let mut args = std::env::args().skip(1);
    let home = args.next().map(PathBuf::from).unwrap_or_else(|| {
        PathBuf::from(std::env::var("HOME").unwrap_or_else(|_| ".".to_string())).join(".raphael")
    });
    let query = args.next().unwrap_or_default();
    let extra: Vec<std::path::PathBuf> = args
        .next()
        .unwrap_or_default()
        .split(',')
        .filter(|s| !s.trim().is_empty())
        .map(|s| std::path::PathBuf::from(s.trim()))
        .collect();
    let index = filter(&build_index_with(&home, &extra), &query);
    println!(
        "{}",
        serde_json::to_string(&index).unwrap_or_else(|_| "{}".to_string())
    );
}
