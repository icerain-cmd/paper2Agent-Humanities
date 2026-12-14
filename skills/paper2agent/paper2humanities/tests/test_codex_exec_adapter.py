import json
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def _codex_on_path():
    # These tests mock subprocess.run; they must not depend on a real codex install.
    with patch("paper2humanities.runtime.model_adapter.shutil.which", return_value="codex"):
        yield

from paper2humanities.runtime.model_adapter import CodexExecAdapter, GenerationFormatFailure, ModelRuntimeUnavailable

TURN = {"text": "Bounded claim", "statement_type": "AUTHOR_CLAIM", "evidence_voice": "AUTHOR",
        "support_ids": ["s1"], "pages": [2], "relation_type": "QUALIFIES", "actor_paper": "p",
        "actor_edition_id": None, "action": "RESPONSE", "semantic_support": "SEMANTICALLY_SUPPORTED",
        "evidence_span": "source span"}

def test_codex_contract_and_fresh_ephemeral_invocation():
    calls = []
    def fake_run(argv, **kwargs):
        calls.append((argv, kwargs))
        Path(argv[argv.index("-o") + 1]).write_text(json.dumps(TURN), encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, "", "")
    with patch("paper2humanities.runtime.model_adapter.subprocess.run", side_effect=fake_run):
        result = CodexExecAdapter().generate_typed_turn(system_contract="bounded", payload={"evidence": []})
    argv, kwargs = calls[0]
    assert argv[:8] == ["codex", "exec", "--ephemeral", "--skip-git-repo-check",
                         "--ignore-user-config", "--ignore-rules", "-s", "read-only"]
    assert argv[argv.index("-m") + 1] == "gpt-6-sol"
    assert "--output-schema" in argv and "-o" in argv
    # Prompt is sent through stdin (`-` sentinel), never as a command-line argument.
    assert argv[-1] == "-"
    assert '"system_contract": "bounded"' in kwargs["input"]
    assert kwargs["encoding"] == "utf-8"
    assert all("system_contract" not in a for a in argv)
    assert kwargs["cwd"].startswith(tempfile.gettempdir())
    assert result.parameters["attempts"] == 1

def test_malformed_retries_once_with_same_packet_then_abstains():
    calls = []
    def fake_run(argv, **kwargs):
        calls.append(kwargs["input"])
        Path(argv[argv.index("-o") + 1]).write_text("{}", encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, "", "")
    with patch("paper2humanities.runtime.model_adapter.subprocess.run", side_effect=fake_run):
        with pytest.raises(GenerationFormatFailure, match="GENERATION_FORMAT_FAILURE"):
            CodexExecAdapter().generate_typed_turn(system_contract="bounded", payload={"nonce": "same"})
    assert len(calls) == 2
    assert '"nonce": "same"' in calls[0] and '"nonce": "same"' in calls[1]
    assert "STRICT RETRY" in calls[1]

def test_grounded_turn_requires_page_and_span():
    from paper2humanities.runtime.model_adapter import validate_typed_turn
    with pytest.raises(GenerationFormatFailure):
        validate_typed_turn({**TURN, "pages": []})


def test_timeout_retries_same_invocation_once_then_succeeds():
    calls = []
    def fake_run(argv, **kwargs):
        calls.append((list(argv), kwargs))
        if len(calls) == 1:
            raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
        Path(argv[argv.index("-o") + 1]).write_text(json.dumps(TURN), encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, "", "")
    with patch("paper2humanities.runtime.model_adapter.subprocess.run", side_effect=fake_run):
        result = CodexExecAdapter().generate_typed_turn(system_contract="bounded", payload={"nonce": "same"})
    assert len(calls) == 2
    assert calls[0][0] == calls[1][0]
    assert calls[0][1]["timeout"] == calls[1][1]["timeout"]
    assert result.parameters["attempts"] == 2
    assert result.parameters["transport_attempts"] == 2
    assert result.parameters["format_attempts"] == 1
    assert result.parameters["timeout_retries"] == 1


def test_double_timeout_becomes_model_runtime_unavailable_after_two_attempts():
    calls = []
    def fake_run(argv, **kwargs):
        calls.append(list(argv))
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
    with patch("paper2humanities.runtime.model_adapter.subprocess.run", side_effect=fake_run):
        with pytest.raises(ModelRuntimeUnavailable, match="TimeoutExpired") as exc:
            CodexExecAdapter().generate_typed_turn(system_contract="bounded", payload={"nonce": "same"})
    assert len(calls) == 2
    assert calls[0] == calls[1]
    assert exc.value.attempts == 2


def test_multiline_korean_prompt_survives_stdin_round_trip(tmp_path):
    """Run a real child process through the stdin path (no mock) with newlines,
    quotes and Korean text that cmd.exe would mangle as an argument."""
    import sys
    script = tmp_path / "fake_codex.py"
    script.write_text(
        "import json,sys,pathlib\n"
        "assert sys.argv[-1] == '-'\n"
        "prompt = sys.stdin.buffer.read().decode('utf-8')\n"
        "pathlib.Path(sys.argv[sys.argv.index('-o') + 1]).write_text(json.dumps({**json.loads(prompt.split(chr(10)+'Return exactly')[0])['input']['turn'], 'text': prompt[:4000]}), encoding='utf-8')\n",
        encoding="utf-8")
    adapter = CodexExecAdapter()
    real_run = subprocess.run
    def run_python(argv, **kwargs):
        return real_run([sys.executable, str(script), *argv[1:]], **kwargs)
    payload = {"turn": TURN, "note": '집구시는 "인용"과\n줄바꿈 & | < > ^ % 를 포함한다'}
    with patch("paper2humanities.runtime.model_adapter.subprocess.run", side_effect=run_python):
        result = adapter.generate_typed_turn(system_contract="bounded", payload=payload)
    echoed = json.loads(result.text)["text"]
    assert '집구시는 \\"인용\\"과\\n줄바꿈 & | < > ^ %' in echoed


def test_resolved_executable_path_is_executed():
    """Windows: availability used shutil.which but execution used the bare name, so
    codex.cmd was found but not runnable (FileNotFoundError)."""
    calls = []
    def fake_run(argv, **kwargs):
        calls.append(argv)
        Path(argv[argv.index("-o") + 1]).write_text(json.dumps(TURN), encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, "", "")
    with patch("paper2humanities.runtime.model_adapter.shutil.which", return_value=r"D:\\npm\\codex.CMD"), \
         patch("paper2humanities.runtime.model_adapter.subprocess.run", side_effect=fake_run):
        CodexExecAdapter().generate_typed_turn(system_contract="bounded", payload={})
    assert calls[0][0] == r"D:\\npm\\codex.CMD"
