"""The guard in other agent tools: ``templates/claude/guard.py --format``.

Each tool's hook input is the one its documentation shows (docs/agent-guards.md),
and the guard runs the way the tool runs it: the input on stdin, the verdict in the
exit code and on stdout. These need no git: the commands they refuse are refused
before the guard asks git anything.
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "templates" / "claude" / "guard.py"


def load(name: str, path: Path):
    """A file as a module, with no bytecode written into templates/."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


guard = load("guard_formats", GUARD)


def claude(command: str, cwd: str) -> dict:
    return {
        "session_id": "abc123",
        "cwd": cwd,
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command, "description": "a command"},
    }


def codex(command: str, cwd: str) -> dict:
    return {
        "session_id": "abc123",
        "transcript_path": None,
        "cwd": cwd,
        "hook_event_name": "PreToolUse",
        "model": "a-model",
        "permission_mode": "default",
        "turn_id": "t1",
        "tool_name": "Bash",
        "tool_use_id": "call_1",
        "tool_input": {"command": command},
    }


def gemini(command: str, cwd: str) -> dict:
    return {
        "session_id": "abc123",
        "transcript_path": "/tmp/t.json",
        "cwd": cwd,
        "hook_event_name": "BeforeTool",
        "timestamp": "2026-12-22T00:00:00Z",
        "tool_name": "run_shell_command",
        "tool_input": {"command": command, "description": "a command"},
    }


def cursor(command: str, cwd: str) -> dict:
    return {
        "conversation_id": "c1",
        "generation_id": "g1",
        "model": "a-model",
        "hook_event_name": "beforeShellExecution",
        "cursor_version": "2.0.0",
        "workspace_roots": [cwd],
        "command": command,
        "cwd": cwd,
        "sandbox": False,
    }


def copilot(command: str, cwd: str) -> dict:
    return {
        "sessionId": "s1",
        "timestamp": 1766361600000,
        "cwd": cwd,
        "toolName": "bash",
        "toolArgs": json.dumps({"command": command, "description": "a command"}),
    }


PAYLOADS = {
    "claude": claude,
    "codex": codex,
    "gemini": gemini,
    "cursor": cursor,
    "copilot": copilot,
}
REFUSED = ["git stash", "cd sub && git push --force origin feat/x"]
REFUSED += ["gh pr merge 1 --admin", "bash -c 'git commit --no-verify -m x'"]


def run(event, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(GUARD), *args],
        input=event if isinstance(event, str) else json.dumps(event),
        capture_output=True,
        text=True,
        check=False,
    )


def deny_json(tool: str, message: str) -> str:
    if tool == "cursor":
        deny = {"permission": "deny", "user_message": message}
        return json.dumps({**deny, "agent_message": message}) + "\n"
    if tool == "copilot":
        deny = {"permissionDecision": "deny", "permissionDecisionReason": message}
        return json.dumps(deny) + "\n"
    return ""


@pytest.mark.parametrize("tool", PAYLOADS)
@pytest.mark.parametrize("given", ["auto", "named"])
@pytest.mark.parametrize("command", REFUSED)
def test_each_tool_gets_the_refusal_it_reads(tmp_path, tool, given, command):
    args = [] if given == "auto" else ["--format", tool]
    done = run(PAYLOADS[tool](command, str(tmp_path)), *args)
    assert done.returncode == 2, done.stderr
    assert done.stderr.startswith("Refused by guard.py: ")
    assert done.stdout == deny_json(tool, done.stderr.rstrip("\n"))


@pytest.mark.parametrize("tool", PAYLOADS)
@pytest.mark.parametrize("command", ["ls -la", "echo 'git stash'", ""])
def test_each_tool_lets_a_harmless_command_through_silently(tmp_path, tool, command):
    done = run(PAYLOADS[tool](command, str(tmp_path)), f"--format={tool}")
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")


@pytest.mark.parametrize("tool", PAYLOADS)
def test_auto_tells_the_tools_apart(tool):
    expected = "claude" if tool == "codex" else tool  # Codex sends Claude's input
    assert guard.detect(PAYLOADS[tool]("ls", "/")) == expected


def test_with_no_arguments_a_claude_code_call_is_read_as_before(tmp_path):
    for command in [*REFUSED, "ls"]:
        event = claude(command, str(tmp_path))
        plain, named = run(event), run(event, "--format", "claude")
        as_codex = run(event, "--format", "codex")
        assert (plain.returncode, plain.stdout, plain.stderr) == (
            named.returncode,
            named.stdout,
            named.stderr,
        )
        assert (plain.returncode, plain.stdout, plain.stderr) == (
            as_codex.returncode,
            as_codex.stdout,
            as_codex.stderr,
        )


def test_copilot_reads_only_the_bash_tool_and_either_form_of_its_arguments():
    event = copilot("git stash", "/")
    assert guard.shell_call(event, "copilot") == ("git stash", "/")
    event["toolArgs"] = {"command": "git stash"}
    assert guard.shell_call(event, "copilot") == ("git stash", "/")
    event["toolName"] = "edit"
    assert guard.shell_call(event, "copilot") == (None, "/")
    assert run(event).returncode == 0


def test_gemini_runs_the_command_in_its_dir_path():
    event = gemini("git stash", "/project")
    event["tool_input"]["dir_path"] = "sub"
    assert guard.shell_call(event, "gemini") == ("git stash", "/project/sub")
    event["tool_input"]["dir_path"] = "/elsewhere"
    assert guard.shell_call(event, "gemini") == ("git stash", "/elsewhere")


def test_a_call_the_guard_cannot_read_never_blocks_the_tool():
    done = run("not json")
    assert done.returncode == 1  # a hook error that blocks nothing in Claude Code
    assert "could not read this call and let it through" in done.stderr
    copilot_call = copilot("git stash", "/")
    copilot_call["toolArgs"] = "{not json"
    done = run(copilot_call)
    assert (done.returncode, done.stdout) == (0, "")  # Copilot refuses on 1
    assert "could not read this call" in done.stderr
    done = run(claude("git stash", "/"), "--format", "windsurf")
    assert done.returncode == 1 and "is not one of" in done.stderr


@pytest.mark.parametrize(
    ("tool", "stdout", "stderr"),
    [
        (
            "claude",
            {
                "systemMessage": "a note",
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "additionalContext": "a note",
                },
            },
            "",
        ),
        ("gemini", {"systemMessage": "a note"}, ""),
        ("cursor", None, "a note\n"),
        ("copilot", None, "a note\n"),
    ],
)
def test_a_note_goes_where_each_tool_shows_one(capsys, tool, stdout, stderr):
    guard.tell("a note", tool)
    out, err = capsys.readouterr()
    assert (json.loads(out) if out else None, err) == (stdout, stderr)


def test_the_guard_stays_small_and_documented():
    assert len(GUARD.read_text().splitlines()) < 800
    assert guard.FORMATS == ("auto", "claude", "codex", "gemini", "cursor", "copilot")
    page = (ROOT / "docs" / "agent-guards.md").read_text()
    for tool in guard.FORMATS[2:]:
        assert f"--format {tool}" in page
    assert "docs/agent-guards.md" in (ROOT / "README.md").read_text()
