//! C ABI for the governance engine, loaded by Python through ``ctypes``.
//!
//! One call: ``raphael_govern_classify(action, deny)`` where both are NUL-terminated
//! UTF-8 strings and ``deny`` is newline-separated (empty string = no deny rules).
//! Returns 0 reversible, 1 irreversible, 2 publish, 3 denied — never anything
//! else, so the caller needs no error channel on the hot path.

use std::ffi::CStr;
use std::os::raw::c_char;

use crate::{Decision, HardBlock, Outcome, Policy};

fn policy() -> Policy {
    Policy::default()
}

/// # Safety
/// Both pointers must be NUL-terminated C strings (or NULL, treated as empty).
#[unsafe(no_mangle)]
pub unsafe extern "C" fn raphael_govern_classify(
    action: *const c_char,
    deny: *const c_char,
) -> i32 {
    let action = if action.is_null() {
        ""
    } else {
        match unsafe { CStr::from_ptr(action) }.to_str() {
            Ok(s) => s,
            Err(_) => return 1, // unreadable input must never run silently
        }
    };
    let deny_text = if deny.is_null() {
        ""
    } else {
        match unsafe { CStr::from_ptr(deny) }.to_str() {
            Ok(s) => s,
            Err(_) => return 1,
        }
    };
    let deny: Vec<String> = deny_text
        .split('\n')
        .filter(|s| !s.is_empty())
        .map(str::to_string)
        .collect();
    match policy().evaluate(&deny, action) {
        Outcome::Run(Decision::Reversible) => 0,
        Outcome::Run(Decision::Irreversible) => 1,
        Outcome::Run(Decision::ExternalPublish) => 2,
        Outcome::Blocked(HardBlock::Denied) => 3,
    }
}

/// Engine version for the Python side to log; bump when the rule table changes.
#[unsafe(no_mangle)]
pub extern "C" fn raphael_govern_abi_version() -> i32 {
    2
}
