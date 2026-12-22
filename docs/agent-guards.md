# The guard in other agent tools

`templates/claude/guard.py` refuses the never-rules of AGENTS.md before a shell command runs. Claude Code runs it
from `.claude/settings.json` (`templates/claude/settings.json`). Codex, Gemini CLI, Cursor and GitHub Copilot each
document a hook that runs before a shell command and can refuse it. Each sends its own input and reads its own
refusal, so the guard takes `--format`:

| `--format` | the hook | the command it reads | a refusal |
| --- | --- | --- | --- |
| `claude` | Claude Code `PreToolUse` on `Bash` | `tool_input.command`, in `cwd` | exit code 2, the reason on stderr |
| `codex` | Codex `PreToolUse` on `Bash` | `tool_input.command`, in `cwd` | exit code 2, the reason on stderr |
| `gemini` | Gemini CLI `BeforeTool` on `run_shell_command` | `tool_input.command`, in `tool_input.dir_path` under `cwd` | exit code 2, the reason on stderr |
| `cursor` | Cursor `beforeShellExecution` | `command`, in `cwd` | exit code 2, the reason on stderr, and `{"permission": "deny", "user_message", "agent_message"}` on stdout |
| `copilot` | Copilot `preToolUse` | `toolArgs.command` when `toolName` is `bash`, in `cwd` | exit code 2, the reason on stderr, and `{"permissionDecision": "deny", "permissionDecisionReason"}` on stdout |
| `auto` (the default) | any of the above | the input says which: `toolName` is Copilot, a top-level `command` is Cursor, `tool_name` `run_shell_command` is Gemini CLI, anything else is Claude Code | that tool's |

Codex sends the same input as Claude Code and reads the same answer, so `auto` reads a Codex call as Claude Code's,
and that is right. With no arguments the guard reads a Claude Code call exactly as before.

A call the guard lets through gets no answer on stdout. Its note (pre-commit is not installed) goes where the tool
shows one: Claude Code and Codex read `systemMessage` and `additionalContext`, Gemini CLI `systemMessage`. Cursor
and Copilot get it on stderr only, because their only answer on stdout is a permission, and `allow` would skip the
approval the user would otherwise give. When the guard cannot read a call it lets the call through with a note on
stderr and exit code 1, which Claude Code, Codex, Gemini CLI and Cursor treat as a hook error that does not block.
Copilot refuses a call on any exit code but 0 and 2, so with `--format copilot` that exit code is 0.

Each snippet runs the guard where `tools/sync_templates.py` copies it, `.claude/guard.py`, so a project keeps one
copy for every tool. The time limit is 600 seconds, as in Claude Code's settings: the guard runs
`pre-commit run --all-files` before a push.

## How each was verified

None was run live with `guard.py`. Each is verified by documentation: the hook input and the refusal come from the
tool's own documentation, read on the date below, and the tests (`tests/test_agent_settings.py`) feed the guard
that documented input.

| tool | documentation | read | verified |
| --- | --- | --- | --- |
| Claude Code | <https://code.claude.com/docs/en/hooks> | 2026-12-22 | live: the settings run it in every Claude Code session |
| Codex | <https://developers.openai.com/codex/hooks> (now served at <https://learn.chatgpt.com/docs/hooks>) | 2026-12-22 | by documentation |
| Gemini CLI | <https://geminicli.com/docs/hooks/reference/>, <https://geminicli.com/docs/hooks/>, <https://geminicli.com/docs/reference/tools/> | 2026-12-22 | by documentation |
| Cursor | <https://cursor.com/docs/agent/hooks> (now served at <https://docs.grok.com/build/agents-window/hooks>, which still names `.cursor/hooks.json`) | 2026-12-22 | by documentation |
| GitHub Copilot (CLI and cloud agent) | <https://docs.github.com/en/copilot/reference/hooks-configuration> | 2026-12-22 | by documentation |

What the documentation leaves open:

- Codex documents `tool_input.command` for `Bash` as a string only where a hook rewrites it. The guard reads a
  string and lets anything else through.
- The Gemini CLI page says that for unpaid and Google One users Gemini CLI was replaced by Antigravity CLI on
  2026-06-18. Antigravity CLI's hooks are not covered here.
- Cursor does not say whether exit code 0 with nothing on stdout counts as no answer or as a failed hook. It lists
  "no output" with the failures, and a failed hook lets the call through unless the hook sets `failClosed`.
- Copilot types `toolArgs` as `unknown`. The guard reads an object, or a string that holds JSON.

## Claude Code

`.claude/settings.json`, from `templates/claude/settings.json`. No `--format`: it is the default.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python3",
            "args": ["${CLAUDE_PROJECT_DIR}/.claude/guard.py"],
            "timeout": 600
          }
        ]
      }
    ]
  }
}
```

## Codex

`.codex/hooks.json` (a trusted project), or the same under `[hooks]` in `config.toml`.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "^Bash$",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$(git rev-parse --show-toplevel)/.claude/guard.py\" --format codex",
            "timeout": 600,
            "statusMessage": "Checking the command against AGENTS.md"
          }
        ]
      }
    ]
  }
}
```

## Gemini CLI

`.gemini/settings.json`. Gemini CLI's `timeout` is in milliseconds.

```json
{
  "hooks": {
    "BeforeTool": [
      {
        "matcher": "run_shell_command",
        "hooks": [
          {
            "type": "command",
            "name": "guard",
            "command": "python3 \"$GEMINI_PROJECT_DIR/.claude/guard.py\" --format gemini",
            "timeout": 600000
          }
        ]
      }
    ]
  }
}
```

## Cursor

`.cursor/hooks.json`. A project hook runs from the project root.

```json
{
  "version": 1,
  "hooks": {
    "beforeShellExecution": [
      {
        "command": "python3 .claude/guard.py --format cursor",
        "timeout": 600
      }
    ]
  }
}
```

## GitHub Copilot

`.github/hooks/guard.json`, read by Copilot CLI and the cloud agent. The hook runs before every tool, and the guard
reads only `bash` calls. A Copilot hook that times out lets the call through.

```json
{
  "version": 1,
  "hooks": {
    "preToolUse": [
      {
        "type": "command",
        "bash": "python3 .claude/guard.py --format copilot",
        "cwd": ".",
        "timeoutSec": 600
      }
    ]
  }
}
```
