"""Old module name -> current module name.

A key is added when a module moves and is never removed; when the target moves again, only its
value changes. Plain dicts and no imports, because a process from an older release reads this file.

A module folded into one that already existed is a key too, only when a catalog-pinned plugin imports
it and the target defines every name the old module published, unchanged. Path guards judge the
target by the first key that names it, so the oldest one is listed first.
"""

MOVES: dict[str, str] = {
    "agent.message_content": "session_rules.turns",
    "batch_runner": "raphael_agent.batch_runner",
    "lineage_adoption": "raphael_agent.lineage_adoption",
    "process_identity": "raphael_agent.process_identity",
    "raphael_constants_scratch": "raphael_agent.raphael_constants_scratch",
    "raphael_constants_scratch_detach": "raphael_agent.raphael_constants_scratch_detach",
    "raphael_constants_scratch_stuck": "raphael_agent.raphael_constants_scratch_stuck",
    "raphael_dir_acl": "raphael_agent.raphael_dir_acl",
    "raphael_launcher": "raphael_agent.raphael_launcher",
    "raphael_logging": "raphael_agent.raphael_logging",
    "raphael_scope": "raphael_agent.raphael_scope",
    "raphael_startup_watchdog": "raphael_agent.raphael_startup_watchdog",
    "raphael_state": "raphael_agent.raphael_state",
    "raphael_state_loop_guard": "raphael_agent.raphael_state_loop_guard",
    "raphael_state_registry": "raphael_agent.raphael_state_registry",
    "raphael_state_wal": "raphael_agent.sqlite_support",
    "raphael_time": "raphael_agent.raphael_time",
    "raphael_yaml": "raphael_agent.raphael_yaml",
    "registration_lifecycle": "raphael_agent.registration_lifecycle",
    "session_keys": "raphael_agent.session_keys",
    "session_rescue": "raphael_agent.session_rescue",
    "session_retention": "raphael_agent.session_retention",
    "sqlite_support": "raphael_agent.sqlite_support",
    "storage_errors": "raphael_agent.storage_errors",
    "storage_limits": "raphael_agent.storage_limits",
    "storage_user_copy": "raphael_agent.storage_user_copy",
    "tools.plugin_guard": "raphael_cli.plugins_install_scan",
    "toolset_distributions": "raphael_agent.toolset_distributions",
    "trajectory_compressor": "raphael_agent.trajectory_compressor",
}
