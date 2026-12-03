"""Flags verified against Claude Code 2.1.195 and 2.1.330, codex-cli 0.166.0 and 0.172.0 help.

``--restricted`` and ``--permission-prompts`` are not used: Claude Code 2.1.195
does not accept them. Read-only tools stay enforced by ``--tools``/``--allowedTools``.

Codex has no all-tools-off flag. Diff-only Codex runs use the same isolation
flags as agent mode, run in an empty temporary directory, and are rejected
when the event log shows any tool item (see ``c3.runners``).
"""

_CLAUDE_CLEAN = [
    '--safe-mode', '--setting-sources', '',
    '--strict-mcp-config', '--no-chrome', '--no-session-persistence',
    '--disable-slash-commands', '--permission-mode', 'dontAsk',
]
CLAUDE_DIFF_ONLY = [*_CLAUDE_CLEAN, '--tools', '']
CLAUDE_AGENT_READONLY = [
    *_CLAUDE_CLEAN, '--tools', 'Read,Glob,Grep',
    '--allowedTools', 'Read,Glob,Grep',
]
CLAUDE_JSON_OUTPUT = ['--output-format', 'json']
CLAUDE_STREAM_OUTPUT = ['--output-format', 'stream-json', '--verbose']
CODEX_AGENT_READONLY = [
    '--ignore-user-config', '--ignore-rules', '--ephemeral',
    '--sandbox', 'read-only', '-c', 'approval_policy="never"',
    '-c', 'project_doc_max_bytes=0', '-c', 'web_search="disabled"',
    '--disable', 'hooks', '--disable', 'memories', '--disable', 'multi_agent',
    '--disable', 'apps', '--disable', 'plugins', '--disable', 'remote_plugin',
]
CODEX_JSON_OUTPUT = ['--json', '--color', 'never']
CODEX_DIFF_ONLY = [*CODEX_AGENT_READONLY, '--skip-git-repo-check']
