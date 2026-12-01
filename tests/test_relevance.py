"""The relevance judge (D5) is `claude -p` blind to the code, on the subscription token."""

import json
import os
from pathlib import Path

import pytest

from placement_choice import relevance

ROOT = Path(__file__).resolve().parent.parent


def test_command_has_no_tools_settings_mcp_or_session():
    cmd = relevance.command("claude", "claude-opus-5-5", "medium")
    assert cmd[:2] == ["claude", "-p"]
    assert cmd[cmd.index("--tools") + 1] == ""
    assert cmd[cmd.index("--setting-sources") + 1] == ""
    assert "--strict-mcp-config" in cmd and "--no-session-persistence" in cmd
    assert cmd[cmd.index("--system-prompt") + 1] == relevance.SYSTEM
    assert cmd[cmd.index("--model") + 1] == "claude-opus-5-5"
    assert "--bare" not in cmd          # --bare never reads the OAuth token


def test_environment_needs_the_token_and_drops_api_keys(monkeypatch):
    monkeypatch.delenv(relevance.TOKEN, raising=False)
    with pytest.raises(SystemExit):
        relevance.environment()
    monkeypatch.setenv(relevance.TOKEN, "tok")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "key")
    env = relevance.environment()
    assert env[relevance.TOKEN] == "tok" and "ANTHROPIC_API_KEY" not in env


def test_judge_runs_in_an_empty_folder_outside_the_repo(monkeypatch):
    seen = {}

    class Done:
        returncode = 0
        stderr = ""
        stdout = json.dumps({"type": "result", "subtype": "success", "is_error": False,
                             "stop_reason": "end_turn", "session_id": "s1", "total_cost_usd": 0.01,
                             "modelUsage": {"claude-opus-5-5": {}},
                             "result": '```json\n{"relevant": ["Owner", "Pet"]}\n```'})

    def fake_run(cmd, input, cwd, env, **kw):
        seen.update(cmd=cmd, input=input, cwd=Path(cwd), files=os.listdir(cwd), env=env)
        return Done()

    monkeypatch.setattr(relevance.subprocess, "run", fake_run)
    r = relevance.judge("claude", "claude-opus-5-5", "medium", "Requirement:\nx", {"PATH": "/bin"})
    assert r["relevant"] == ["Owner", "Pet"] and r["model"] == "claude-opus-5-5" and r["session_id"] == "s1"
    assert seen["files"] == [] and ROOT not in seen["cwd"].parents and seen["cwd"] != ROOT
    assert not seen["cwd"].exists()     # removed after the call
    assert seen["input"] == "Requirement:\nx"


def test_judge_stops_on_an_error(monkeypatch):
    class Failed:
        returncode = 1
        stderr = ""
        stdout = json.dumps({"is_error": True, "subtype": "error", "result": "Invalid API key"})

    monkeypatch.setattr(relevance.subprocess, "run", lambda *a, **k: Failed())
    with pytest.raises(SystemExit, match="Invalid API key"):
        relevance.judge("claude", "m", "medium", "t", {})
