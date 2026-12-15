//! Raphael governance policy engine — P0 item 1 of RAPHAEL-FEATURE-RESEARCH.md, in the
//! target language (Rust). Deterministic, zero-dep, no LLM call on the hot path.
//!
//! Classifies every action into exactly one of:
//! - `Reversible`      → run silently and autonomously (the default)
//! - `Irreversible`    → exactly one confirmation (data loss, key/identity rotation,
//!                        destructive DB/host ops, forced pushes)
//! - `ExternalPublish` → confirm unless explicitly requested in the current turn
//!                        (posting, sending mail, merging PRs, pushing to shared remotes)
//!
//! Separately, `is_denied` is a HARD block — never a prompt, never downgraded
//! (upstream `approvals.deny` semantics preserved, including under yolo).
//!
//! Engine/prompt contract (must match the Raphael system prompt exactly):
//! reversible = silent, irreversible = confirm, publish = confirm-unless-requested.
//!
//! Matching is per *simple command*, not per raw string. The action is split on
//! shell control operators, wrappers (`sudo`, `env`, `timeout`, `xargs` …) are
//! peeled off, and `bash -c '…'` / `eval` / `$(…)` / backticks are unwrapped
//! before the verb is classified. A destructive word inside an argument —
//! `grep "rm -rf"`, `git commit -m "delete from cache"`, `sed 's/deploy/x/'` —
//! is text, not an action; the command being run is what decides the class.
//! A compound line takes the worst verdict of its parts.

pub mod ffi;

/// The decision class for an action.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Decision {
    /// Run silently, no human in the loop. Undo path = checkpoints/rollback.
    Reversible,
    /// Confirm unless explicitly requested in the current turn; unattended jobs queue.
    ExternalPublish,
    /// Exactly one confirmation, then logged.
    Irreversible,
}

impl Decision {
    fn rank(self) -> u8 {
        match self {
            Decision::Reversible => 0,
            Decision::ExternalPublish => 1,
            Decision::Irreversible => 2,
        }
    }
}

/// A hard block. Never a prompt, never downgraded, wins over every mode.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum HardBlock {
    Denied,
}

/// Outcome of a full policy evaluation.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Outcome {
    Run(Decision),
    Blocked(HardBlock),
}

/// The policy: a deny list plus the built-in classification rules.
#[derive(Debug, Clone, Default)]
pub struct Policy;

const SHELLS: &[&str] = &["bash", "sh", "zsh", "dash", "ksh", "ash", "fish"];

/// Commands that only wrap another command; their own flags carry no decision.
const WRAPPERS: &[&str] = &[
    "sudo", "doas", "env", "nohup", "command", "builtin", "exec", "time",
    "nice", "ionice", "stdbuf", "xargs", "setsid", "unbuffer", "timeout",
    "chroot",
];

/// The command itself destroys data, a host, or an identity: irreversible.
const DESTRUCTIVE_VERBS: &[&str] = &[
    "rm", "rmdir", "unlink", "shred", "dd", "wipefs", "wipe", "mkswap",
    "swapoff", "fdisk", "sfdisk", "parted", "sgdisk", "blkdiscard",
    "kill", "killall", "pkill", "skill",
    "shutdown", "reboot", "halt", "poweroff",
    "passwd", "chpasswd", "userdel", "groupdel",
];

/// curl/wget flags that send a body or pick a non-read method.
const HTTP_BODY_FLAGS: &[&str] = &[
    "-d", "--data", "--data-raw", "--data-binary", "--data-urlencode",
    "--json", "-F", "--form", "-T", "--upload-file", "--post-data",
    "--post-file",
];

const SQL_DESTRUCTIVE: &[&str] = &[
    "delete from", "drop table", "drop database", "drop schema", "drop index",
    "drop view", "truncate table", "truncate ", "alter table",
];

/// Wrapper flags that consume the next token as their value. Per wrapper, because
/// `sudo -n` takes nothing while `nice -n 10` and `xargs -n 1` do.
fn wrapper_value_flags(bare: &str) -> &'static [&'static str] {
    match bare {
        "sudo" => &[
            "-u", "--user", "-g", "--group", "-p", "--prompt", "-C", "--close-from",
            "-D", "--chdir", "-R", "--chroot", "-T", "--command-timeout",
        ],
        "doas" => &["-u"],
        "env" => &["-u", "--unset", "-C", "--chdir", "-S", "--split-string"],
        "timeout" => &["-s", "--signal", "-k", "--kill-after"],
        "nice" => &["-n", "--adjustment"],
        "ionice" => &["-c", "--class", "-n", "--classdata"],
        "stdbuf" => &["-i", "-o", "-e"],
        "xargs" => &["-I", "-n", "-L", "-P", "-s", "-d", "-E", "-a"],
        "time" => &["-f", "--format", "-o", "--output"],
        "exec" => &["-a"],
        _ => &[],
    }
}

// ── shell parsing ─────────────────────────────────────────────────────────────

/// First whitespace-delimited word (quotes respected) and the remainder.
fn take_word(text: &str) -> (&str, &str) {
    let s = text.trim_start();
    let mut quote: Option<char> = None;
    let mut chars = s.char_indices();
    let mut break_at = s.len();
    while let Some((i, c)) = chars.next() {
        if let Some(q) = quote {
            if c == '\\' && q == '"' {
                chars.next();
                continue;
            }
            if c == q {
                quote = None;
            }
            continue;
        }
        match c {
            '\'' | '"' => quote = Some(c),
            '\\' => {
                chars.next();
            }
            c if c.is_whitespace() => {
                break_at = i;
                break;
            }
            _ => {}
        }
    }
    (&s[..break_at], &s[break_at..])
}

fn basename(word: &str) -> &str {
    word.rsplit('/').next().unwrap_or(word)
}

/// Drop one layer of matching quotes around the whole string.
fn unquote(text: &str) -> String {
    let t = text.trim();
    let chars: Vec<char> = t.chars().collect();
    if chars.len() >= 2 && chars[0] == chars[chars.len() - 1] && (chars[0] == '\'' || chars[0] == '"')
    {
        chars[1..chars.len() - 1].iter().collect()
    } else {
        t.to_string()
    }
}

/// `FOO=bar` (an environment assignment, not a command).
fn is_assignment(word: &str) -> bool {
    let Some((name, _)) = word.split_once('=') else {
        return false;
    };
    let mut chars = name.chars();
    let Some(first) = chars.next() else {
        return false;
    };
    (first.is_alphabetic() || first == '_')
        && chars.all(|c| c.is_alphanumeric() || c == '_')
}

/// Drop leading `-x` flags (and the values of flags that take one).
fn skip_flags(text: &str, values: &[&str]) -> String {
    let mut t = text.to_string();
    loop {
        let (word, rest) = take_word(&t);
        if word.is_empty() || !word.starts_with('-') {
            return t;
        }
        let mut next = rest.to_string();
        if values.contains(&word) {
            let after = {
                let (_, a) = take_word(&next);
                a.to_string()
            };
            next = after;
        }
        t = next;
    }
}

/// Remainder after a wrapper's own flags/assignments, i.e. the wrapped command.
fn skip_wrapper(bare: &str, rest: &str) -> String {
    let values = wrapper_value_flags(bare);
    let mut text = rest.to_string();
    if bare == "timeout" || bare == "chroot" {
        let t = skip_flags(&text, values);
        let (_, after) = take_word(&t);
        return after.to_string();
    }
    loop {
        let (word, tail) = take_word(&text);
        if word.is_empty() {
            return tail.to_string();
        }
        if is_assignment(word) {
            text = tail.to_string();
            continue;
        }
        if word.starts_with('-') {
            let mut next = tail.to_string();
            if values.contains(&word) {
                let after = {
                    let (_, a) = take_word(&next);
                    a.to_string()
                };
                next = after;
            }
            text = next;
            continue;
        }
        return text;
    }
}

/// The script passed after `bash -c` / `sh -lc` etc., if any.
fn shell_payload(rest: &str) -> Option<String> {
    let mut text = rest.to_string();
    loop {
        let (word, tail) = take_word(&text);
        if word.is_empty() {
            return None;
        }
        let combined = word.starts_with('-')
            && !word.starts_with("--")
            && word.len() > 1
            && word[1..].contains('c')
            && word[1..].chars().all(|c| c.is_ascii_alphanumeric());
        if word == "-c" || combined {
            return Some(tail.to_string());
        }
        text = tail.to_string();
    }
}

/// Strip wrappers and unwrap shell payloads until a real command is left.
fn normalize(text: &str, depth: u32) -> String {
    if depth > 4 {
        return text.trim().to_string();
    }
    let mut s = text.to_string();
    loop {
        let trimmed = s.trim_start().trim_start_matches('(').trim_start();
        let mut t = trimmed;
        while t.starts_with('!') && !t.starts_with("!=") {
            t = t[1..].trim_start();
        }
        let (word, rest) = take_word(t);
        if word.is_empty() {
            return String::new();
        }
        let bare = basename(word);
        if is_assignment(word) {
            s = rest.to_string();
            continue;
        }
        if SHELLS.contains(&bare) {
            if let Some(payload) = shell_payload(rest) {
                return normalize(&unquote(&payload), depth + 1);
            }
            return format!("{} {}", bare, rest).trim().to_string();
        }
        if bare == "eval" {
            return normalize(&unquote(rest), depth + 1);
        }
        if WRAPPERS.contains(&bare) {
            s = skip_wrapper(bare, rest);
            continue;
        }
        return format!("{} {}", bare, rest).trim().to_string();
    }
}

/// Split a shell line into simple commands, including substitution payloads.
fn segments(action: &str, depth: u32) -> Vec<String> {
    if depth > 4 {
        let t = action.trim();
        return if t.is_empty() { vec![] } else { vec![t.to_string()] };
    }
    let chars: Vec<char> = action.chars().collect();
    let n = chars.len();
    let mut out: Vec<String> = Vec::new();
    let mut cur = String::new();
    let mut quote: Option<char> = None;
    let mut i = 0usize;

    while i < n {
        let c = chars[i];
        // Command substitution is an action too, even inside double quotes.
        if (c == '`' || c == '$') && quote != Some('\'') {
            if c == '`' {
                if let Some(end) = (i + 1..n).find(|&j| chars[j] == '`') {
                    let inner: String = chars[i + 1..end].iter().collect();
                    out.extend(segments(&inner, depth + 1));
                    cur.push(' ');
                    i = end + 1;
                    continue;
                }
            } else if i + 1 < n && chars[i + 1] == '(' {
                let mut j = i + 2;
                let mut nesting = 1i32;
                let mut inner_quote: Option<char> = None;
                while j < n {
                    let d = chars[j];
                    if let Some(q) = inner_quote {
                        if d == '\\' && q == '"' {
                            j += 2;
                            continue;
                        }
                        if d == q {
                            inner_quote = None;
                        }
                    } else if d == '\'' || d == '"' {
                        inner_quote = Some(d);
                    } else if d == '(' {
                        nesting += 1;
                    } else if d == ')' {
                        nesting -= 1;
                        if nesting == 0 {
                            break;
                        }
                    }
                    j += 1;
                }
                if j < n {
                    let inner: String = chars[i + 2..j].iter().collect();
                    out.extend(segments(&inner, depth + 1));
                    cur.push(' ');
                    i = j + 1;
                    continue;
                }
            }
        }
        if let Some(q) = quote {
            cur.push(c);
            if c == '\\' && q == '"' && i + 1 < n {
                cur.push(chars[i + 1]);
                i += 2;
                continue;
            }
            if c == q {
                quote = None;
            }
            i += 1;
            continue;
        }
        match c {
            '\'' | '"' => {
                quote = Some(c);
                cur.push(c);
            }
            '\\' if i + 1 < n => {
                cur.push(c);
                cur.push(chars[i + 1]);
                i += 2;
                continue;
            }
            ';' | '\n' => {
                let text = cur.trim().to_string();
                if !text.is_empty() {
                    out.push(text);
                }
                cur.clear();
            }
            '&' | '|' => {
                // `2>&1` and `&>` are redirections, not control operators.
                if c == '&' && i > 0 && (chars[i - 1] == '<' || chars[i - 1] == '>') {
                    cur.push(c);
                    i += 1;
                    continue;
                }
                if c == '&' && i + 1 < n && chars[i + 1] == '>' {
                    cur.push(c);
                    i += 1;
                    continue;
                }
                if i + 1 < n && chars[i + 1] == c {
                    i += 1;
                }
                let text = cur.trim().to_string();
                if !text.is_empty() {
                    out.push(text);
                }
                cur.clear();
            }
            _ => cur.push(c),
        }
        i += 1;
    }
    let text = cur.trim().to_string();
    if !text.is_empty() {
        out.push(text);
    }
    out
}

// ── verb classification ───────────────────────────────────────────────────────

fn first(rest: &str) -> &str {
    rest.split_whitespace().next().unwrap_or("")
}

/// `host:path` (rsync/scp) rather than a local `a:b` filename.
fn remote_target(word: &str) -> bool {
    if !word.contains(':')
        || word.starts_with('/')
        || word.starts_with("./")
        || word.starts_with("../")
    {
        return false;
    }
    let host = word.split(':').next().unwrap_or("");
    !host.is_empty() && !host.contains('/') && !host.starts_with('-')
}

fn git_class(rest: &str) -> Option<Decision> {
    let words: Vec<&str> = rest.split_whitespace().collect();
    let sub = *words.first()?;
    let args = &words[1..];
    match sub {
        "push" => {
            let force = args.iter().any(|w| {
                *w == "-f"
                    || w.starts_with("--force")
                    || (w.starts_with('-') && !w.starts_with("--") && w[1..].contains('f'))
            });
            Some(if force {
                Decision::Irreversible
            } else {
                Decision::ExternalPublish
            })
        }
        "reset" => {
            if args.contains(&"--hard") {
                Some(Decision::Irreversible)
            } else {
                None
            }
        }
        "clean" => {
            let short: String = args
                .iter()
                .filter(|w| w.starts_with('-') && !w.starts_with("--"))
                .map(|w| &w[1..])
                .collect();
            if args.contains(&"--force")
                || (short.contains('f') && (short.contains('d') || short.contains('x')))
            {
                Some(Decision::Irreversible)
            } else {
                Some(Decision::Reversible)
            }
        }
        "filter-branch" | "filter-repo" => Some(Decision::Irreversible),
        "send-email" => Some(Decision::ExternalPublish),
        "branch" => {
            if args.contains(&"-D") {
                Some(Decision::Irreversible)
            } else {
                None
            }
        }
        _ => None,
    }
}

fn gh_class(rest: &str) -> Option<Decision> {
    let words: Vec<&str> = rest.split_whitespace().collect();
    let sub = *words.first()?;
    let second = words.get(1).copied().unwrap_or("");
    if sub == "pr" && second == "merge" {
        return Some(Decision::ExternalPublish);
    }
    if sub == "release" && ["create", "delete", "edit", "upload"].contains(&second) {
        return Some(Decision::ExternalPublish);
    }
    if sub == "issue" && ["create", "close", "comment", "edit", "delete"].contains(&second) {
        return Some(Decision::ExternalPublish);
    }
    if sub == "repo" && second == "delete" {
        return Some(Decision::Irreversible);
    }
    if sub == "api" {
        let mut method = String::new();
        for (index, word) in words.iter().enumerate().skip(1) {
            if (*word == "-X" || *word == "--method") && index + 1 < words.len() {
                method = words[index + 1].to_uppercase();
            } else if let Some(value) = word.strip_prefix("--method=") {
                method = value.to_uppercase();
            } else if ["-f", "--field", "-F", "--raw-field", "--input"].contains(word) {
                return Some(Decision::ExternalPublish);
            }
        }
        return Some(if !method.is_empty() && method != "GET" && method != "HEAD" {
            Decision::ExternalPublish
        } else {
            Decision::Reversible
        });
    }
    None
}

fn http_class(rest: &str) -> Decision {
    let words: Vec<&str> = rest.split_whitespace().collect();
    let mut method = String::new();
    let mut index = 0usize;
    while index < words.len() {
        let word = words[index];
        if (word == "-X" || word == "--request") && index + 1 < words.len() {
            method = words[index + 1].to_uppercase();
            index += 2;
            continue;
        }
        if let Some(value) = word.strip_prefix("--request=") {
            method = value.to_uppercase();
        } else if let Some(value) = word.strip_prefix("--method=") {
            method = value.to_uppercase();
        } else if let Some(value) = word.strip_prefix("-X") {
            if !value.is_empty() {
                method = value.to_uppercase();
            }
        }
        if HTTP_BODY_FLAGS.contains(&word)
            || word.starts_with("--data")
            || word.starts_with("--post")
        {
            return Decision::ExternalPublish;
        }
        index += 1;
    }
    if !method.is_empty() && method != "GET" && method != "HEAD" && method != "OPTIONS" {
        Decision::ExternalPublish
    } else {
        Decision::Reversible
    }
}

fn sql_class(rest: &str) -> Option<Decision> {
    let low = rest.to_lowercase();
    if SQL_DESTRUCTIVE.iter().any(|k| low.contains(k)) {
        Some(Decision::Irreversible)
    } else {
        None
    }
}

/// A verdict for verbs we know structurally, else `None` (fall through).
fn classify_verb(verb: &str, rest: &str) -> Option<Decision> {
    if verb.is_empty() {
        return None;
    }
    if DESTRUCTIVE_VERBS.contains(&verb) {
        if ["kill", "killall", "pkill"].contains(&verb)
            && rest.split_whitespace().any(|w| w == "-0")
        {
            return Some(Decision::Reversible); // signal 0 is a probe, not a kill
        }
        return Some(Decision::Irreversible);
    }
    if verb.starts_with("mkfs") {
        return Some(Decision::Irreversible);
    }
    if verb == "crontab" {
        return if rest.split_whitespace().any(|w| w == "-r") {
            Some(Decision::Irreversible)
        } else {
            None
        };
    }
    if verb == "chmod"
        && rest.split_whitespace().any(|w| w == "-R")
        && rest.split_whitespace().any(|w| w == "000" || w == "0000")
    {
        return Some(Decision::Irreversible);
    }
    if verb == "systemctl"
        && [
            "poweroff", "reboot", "halt", "kexec", "suspend", "hibernate",
        ]
        .contains(&first(rest))
    {
        return Some(Decision::Irreversible);
    }
    if verb == "find" {
        let words: Vec<&str> = rest.split_whitespace().collect();
        if words.contains(&"-delete") {
            return Some(Decision::Irreversible);
        }
        if let Some(index) = words.iter().position(|w| *w == "-exec") {
            if let Some(next) = words.get(index + 1) {
                if ["rm", "shred", "unlink", "wipefs"].contains(&basename(next)) {
                    return Some(Decision::Irreversible);
                }
            }
        }
        return None;
    }
    match verb {
        "git" => return git_class(rest),
        "gh" => return gh_class(rest),
        "curl" | "wget" => return Some(http_class(rest)),
        "psql" | "mysql" | "mariadb" | "sqlite3" | "clickhouse-client" | "duckdb" => {
            return sql_class(rest);
        }
        "npm" | "pnpm" | "yarn" | "bun" => {
            return if ["publish", "unpublish", "deprecate"].contains(&first(rest)) {
                Some(Decision::ExternalPublish)
            } else {
                None
            };
        }
        "cargo" => {
            return if ["publish", "yank"].contains(&first(rest)) {
                Some(Decision::ExternalPublish)
            } else {
                None
            };
        }
        "poetry" | "twine" | "flit" | "hatch" => {
            return if rest
                .split_whitespace()
                .any(|w| w == "publish" || w == "upload")
            {
                Some(Decision::ExternalPublish)
            } else {
                None
            };
        }
        "docker" | "podman" | "nerdctl" => {
            return if first(rest) == "push" {
                Some(Decision::ExternalPublish)
            } else {
                None
            };
        }
        "scp" | "sftp" => return Some(Decision::ExternalPublish),
        "rsync" => {
            let words: Vec<&str> = rest.split_whitespace().collect();
            if words
                .iter()
                .any(|w| *w == "--delete" || w.starts_with("--delete-"))
            {
                return Some(Decision::Irreversible);
            }
            return if words.iter().any(|w| remote_target(w)) {
                Some(Decision::ExternalPublish)
            } else {
                None
            };
        }
        _ => {}
    }
    None
}

fn classify_simple(text: &str) -> Decision {
    let normalized = normalize(text, 0);
    if normalized.is_empty() {
        return Decision::Reversible;
    }
    let (word, rest) = take_word(&normalized);
    if let Some(decision) = classify_verb(basename(word), rest) {
        return decision;
    }
    let upper = normalized.to_uppercase();
    if ["DROP ", "TRUNCATE ", "DELETE ", "ALTER ", "GRANT ", "REVOKE "]
        .iter()
        .any(|p| upper.starts_with(p))
    {
        return Decision::Irreversible;
    }
    Decision::Reversible
}

impl Policy {
    /// Classify an action. Order: deny list → per-simple-command classification.
    /// Deny patterns match as substrings ANYWHERE in the action — a hard block
    /// is intentionally broader than classification, so `echo rm -rf` lookalikes
    /// are caught too.
    pub fn evaluate(&self, deny: &[String], action: &str) -> Outcome {
        if deny.iter().any(|d| !d.is_empty() && action.contains(d.as_str())) {
            return Outcome::Blocked(HardBlock::Denied);
        }
        let mut worst = Decision::Reversible;
        for segment in segments(action, 0) {
            let decision = classify_simple(&segment);
            if decision.rank() > worst.rank() {
                worst = decision;
            }
            if worst == Decision::Irreversible {
                break;
            }
        }
        Outcome::Run(worst)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use Decision::*;

    fn run(p: &Policy, deny: &[String], a: &str) -> Decision {
        match p.evaluate(deny, a) {
            Outcome::Run(d) => d,
            Outcome::Blocked(_) => panic!("expected run, got block for {a:?}"),
        }
    }

    #[test]
    fn reversible_work_is_silent() {
        let p = Policy::default();
        for a in [
            "git commit -m x",
            "cargo test -q",
            "pacman -S --noconfirm grim",
            "python3 bench.py",
            "systemctl --user restart kokoro",
            "mkdir -p native/x",
            "chown -R me:me build/",
            "cargo test 2>&1 | tail -5",
        ] {
            assert_eq!(run(&p, &[], a), Reversible, "{a}");
        }
    }

    #[test]
    fn destructive_is_one_confirm() {
        let p = Policy::default();
        for a in [
            "git push --force origin main",
            "git reset --hard HEAD~3",
            "DROP TABLE sessions;",
            "shutdown -h now",
            "rm -rf /",
            "sudo -u root dd if=/dev/zero of=/dev/sda",
            "bash -c 'rm -rf /tmp/x'",
            "find . -name '*.py' -delete",
        ] {
            assert_eq!(run(&p, &[], a), Irreversible, "{a}");
        }
    }

    #[test]
    fn external_publish_is_gated() {
        let p = Policy::default();
        for a in [
            "git push origin raphael",
            "gh pr merge 41 --squash",
            "cargo publish -p raphael-core",
            "curl -X POST https://api.example.com/hook -d '{}'",
            "curl -sS -X POST https://api.example.com/hook",
            "npm publish",
            "docker push img:tag",
            "scp file host:/tmp",
        ] {
            assert_eq!(run(&p, &[], a), ExternalPublish, "{a}");
        }
    }

    #[test]
    fn words_in_arguments_are_not_actions() {
        // The over-caution regression set: text that mentions a destructive verb
        // must not be classified as that verb.
        let p = Policy::default();
        for a in [
            "grep \"delete from\" notes.txt",
            "echo \"rm -rf /tmp/x\"",
            "git log --grep=\"delete from\"",
            "git commit -m \"delete from cache\"",
            "sed -n '1,5p' deploy.md",
            "printf 'deploy\\n'",
            "npm run deploy",
            "psql -c \"SELECT * FROM sessions\"",
            "curl -sS https://example.com/api",
            "find . -name \"*.py\"",
        ] {
            assert_eq!(run(&p, &[], a), Reversible, "{a}");
        }
    }

    #[test]
    fn wrappers_and_substitutions_are_unwrapped() {
        let p = Policy::default();
        assert_eq!(run(&p, &[], "env FOO=1 nohup sudo -n reboot"), Irreversible);
        assert_eq!(run(&p, &[], "timeout 30 rm -rf /x"), Irreversible);
        assert_eq!(run(&p, &[], "echo $(rm -rf /tmp/x)"), Irreversible);
        assert_eq!(run(&p, &[], "echo `dd if=/dev/zero of=/dev/sda`"), Irreversible);
        assert_eq!(
            run(&p, &[], "env -i FOO=1 bash -c 'git push --force origin main'"),
            Irreversible
        );
        assert_eq!(run(&p, &[], "true && git push origin main"), ExternalPublish);
        assert_eq!(run(&p, &[], "ls | grep deploy"), Reversible);
    }

    #[test]
    fn deny_is_hard_block_even_for_reversible_lookalikes() {
        let p = Policy::default();
        let deny = vec!["rm -rf".to_string()];
        // substring-broad: even echoed/disguised forms are hard-blocked
        for a in ["rm -rf /tmp/x", "echo rm -rf", "bash -c 'rm -rf /tmp/y'"] {
            assert_eq!(p.evaluate(&deny, a), Outcome::Blocked(HardBlock::Denied), "{a}");
        }
        // deny does not leak into actions that do not contain the pattern
        assert_eq!(run(&p, &deny, "git commit -m 'add sudo alias'"), Reversible);
    }

    #[test]
    fn unknown_verbs_default_to_reversible() {
        // With no destructive verb at the head, an unrecognized command is routine
        // work; the upstream scanners still run above governance.
        let p = Policy::default();
        for a in ["head -n 5 README.md", "jq . package.json", "git status"] {
            assert_eq!(run(&p, &[], a), Reversible, "{a}");
        }
    }

    #[test]
    fn first_command_does_not_hide_a_later_one() {
        let p = Policy::default();
        assert_eq!(run(&p, &[], "cd /tmp && rm -rf build"), Irreversible);
        assert_eq!(run(&p, &[], "git status; git push"), ExternalPublish);
    }

    #[test]
    fn every_decision_is_total() {
        // property: evaluate never panics and always yields an outcome
        let p = Policy::default();
        for a in ["", " ", "\n", "€€€", "git", "rm", "&&&", "'", "$(", "`"] {
            let _ = p.evaluate(&[], a);
        }
    }
}
