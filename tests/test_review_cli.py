import json

from c3 import cli
from c3.config import ReviewerSpec
from c3.models import PullRequest, Reference, save_json
from c3.runners import RunResult


def make_pr(dataset="D1", number=1, sha="b" * 40):
    return PullRequest(f"org/example#{number}", dataset, "org/example", number,
                       "Title", "Body", "a" * 40, sha,
                       "diff --git a/Main.java b/Main.java\n+class Main {}\n", [])


class FakeRunner:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []
        self.spec = ReviewerSpec("claude", "claude_cli", "fixture-model")
        self.tool_version = "fixture-version"

    def run(self, system, user, workdir, allow_read_tools):
        self.calls.append((system, user, workdir, allow_read_tools))
        if not self.responses:
            return RunResult("[]", {})
        value = self.responses.pop(0)
        return value


def write_pr(root, pr):
    path = root / "prs" / pr.dataset / f"{pr.pr_id.replace('/', '__')}.json"
    save_json(pr, path)
    save_json({"dataset": pr.dataset, "evaluation": {"prs": 1},
               "selected_pr_ids": [pr.pr_id]}, path.parent / "_meta.json")


def invoke(dataset="D1"):
    return cli.main(["review", "--reviewer", "claude", "--mode", "diff",
                     "--runs", "1", "--dataset", dataset])


def test_review_cli_fresh_run_and_resume_skips_matching_result(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    write_pr(tmp_path, make_pr())
    runner = FakeRunner(RunResult('[{"file":"Main.java","line":1,"comment":"issue","category":"testing"}]', {}))
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)

    assert invoke() == 0
    assert invoke() == 0
    assert len(runner.calls) == 1
    output = tmp_path / "reviews/D1/claude/diff/run1/org__example#1.json"
    record = json.loads(output.read_text())
    assert record["comments"][0]["comment"] == "issue"
    assert record["fingerprint"]


def test_review_cli_changed_input_refuses_to_reuse_saved_result(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    write_pr(tmp_path, make_pr())
    runner = FakeRunner(RunResult("[]", {}))
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)
    assert invoke() == 0

    write_pr(tmp_path, make_pr(sha="c" * 40))
    assert invoke() == 1
    assert "fingerprint" in capsys.readouterr().err
    assert len(runner.calls) == 1


def test_review_cli_reruns_structurally_invalid_saved_result(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    write_pr(tmp_path, make_pr())
    runner = FakeRunner(RunResult("[]", {}), RunResult("[]", {}))
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)
    assert invoke() == 0

    artifact = tmp_path / "reviews/D1/claude/diff/run1/org__example#1.json"
    record = json.loads(artifact.read_text())
    record["comments"] = [{}]
    artifact.write_text(json.dumps(record))
    assert invoke() == 0
    assert len(runner.calls) == 2


def test_review_cli_rejects_malformed_existing_artifact(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    write_pr(tmp_path, make_pr())
    artifact = tmp_path / "reviews/D1/claude/diff/run1/org__example#1.json"
    artifact.parent.mkdir(parents=True)
    artifact.write_text("[]")
    runner = FakeRunner(RunResult("[]", {}))
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)

    assert invoke() == 1
    assert "Invalid review artifact" in capsys.readouterr().err
    assert not runner.calls


def test_agent_checkouts_use_unique_destinations_for_same_pr_number(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    prs = [make_pr("D1", 1), make_pr("D1", 1)]
    prs[1].repo = "org/other"
    prs[1].pr_id = "org/other#1"
    for pr in prs:
        path = tmp_path / "prs/D1" / f"{pr.pr_id.replace('/', '__')}.json"
        save_json(pr, path)
    save_json({"dataset": "D1", "selected_pr_ids": [pr.pr_id for pr in prs]},
              tmp_path / "prs/D1/_meta.json")
    destinations = []

    def checkout(url, sha, dest):
        dest.mkdir()
        destinations.append(dest)
        return dest

    runner = FakeRunner(RunResult("[]", {}), RunResult("[]", {}))
    monkeypatch.setattr(cli, "prepare_checkout", checkout)
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)
    assert cli.main(["review", "--reviewer", "claude", "--mode", "agent",
                     "--runs", "1", "--dataset", "D1"]) == 0
    assert len(set(destinations)) == 2


def test_review_cli_requires_classified_d2_manifest(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    write_pr(tmp_path, make_pr("D2"))
    runner = FakeRunner(RunResult("[]", {}))
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)

    assert invoke("D2") == 1
    assert "classified/D2" in capsys.readouterr().err.replace("\\", "/")
    assert not runner.calls


def test_review_cli_requires_d2_retained_ids_in_classified_manifest(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    pr = make_pr("D2")
    write_pr(tmp_path, pr)
    classified = tmp_path / "classified/D2"
    save_json({"dataset": "D2", "selected_pr_ids": [pr.pr_id],
               "input_pr_count": 1, "retained_pr_count": 1, "error_count": 0},
              classified / "_meta.json")
    save_json(pr, classified / f"{pr.pr_id.replace('/', '__')}.json")
    runner = FakeRunner(RunResult("[]", {}))
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)

    assert invoke("D2") == 1
    assert "retained_pr_ids" in capsys.readouterr().err
    assert not runner.calls


def test_review_cli_retries_parse_failure_and_persists_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    write_pr(tmp_path, make_pr())
    runner = FakeRunner(RunResult("not json", {}), RunResult("[]", {}))
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)

    assert invoke() == 0
    assert len(runner.calls) == 2
    record = json.loads((tmp_path / "reviews/D1/claude/diff/run1/org__example#1.json").read_text())
    assert record["parse_error"] is False
    assert record["comments"] == []


def test_review_cli_codex_diff_records_diff_flags(tmp_path, monkeypatch):
    from c3.cli_flags import CODEX_DIFF_ONLY, CODEX_JSON_OUTPUT

    class CodexCliRunner(FakeRunner):
        def __init__(self):
            super().__init__()
            self.spec = ReviewerSpec("gpt", "codex_cli", "fixture-model")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_GPT", "fixture-model")
    write_pr(tmp_path, make_pr())
    runner = CodexCliRunner()
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)

    assert cli.main(["review", "--reviewer", "gpt", "--mode", "diff",
                     "--runs", "1", "--dataset", "D1"]) == 0
    record = json.loads((tmp_path / "reviews/D1/gpt/diff/run1/org__example#1.json").read_text())
    assert record["fingerprint_input"]["flags"] == CODEX_DIFF_ONLY + CODEX_JSON_OUTPUT
    assert CODEX_DIFF_ONLY


def test_review_cli_logs_rejected_tool_attempts(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    write_pr(tmp_path, make_pr())
    runner = FakeRunner(RunResult("", {"tool_items": ["command_execution"]}, "tool_use: command_execution"),
                        RunResult("[]", {}))
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)

    assert invoke() == 0
    assert invoke() == 0
    log = tmp_path / "reviews/D1/claude/diff/rejected_attempts.jsonl"
    entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert len(entries) == 1
    assert entries[0]["pr_id"] == "org/example#1" and entries[0]["run_idx"] == 1
    assert entries[0]["error"] == "tool_use: command_execution"
    record = json.loads((tmp_path / "reviews/D1/claude/diff/run1/org__example#1.json").read_text())
    assert record["error"] is None


def test_probe_review_version_uses_configured_executable():
    calls = []

    class ClaudeCliRunner:
        tool_version = None
        executable = "X:/bin/claude.exe"

        def exec_fn(self, argv, **kwargs):
            calls.append(argv)
            from types import SimpleNamespace
            return SimpleNamespace(returncode=0, stdout="2.1.195\n", stderr="")

    runner = ClaudeCliRunner()
    runner.exec_fn = runner.exec_fn
    assert cli._probe_review_version(runner) == "2.1.195"
    assert calls == [["X:/bin/claude.exe", "--version"]]


def test_review_cli_tolerates_temp_cleanup_errors(tmp_path, monkeypatch):
    seen = []
    real = cli.TemporaryDirectory

    def recording(*args, **kwargs):
        seen.append(kwargs)
        return real(*args, **kwargs)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    write_pr(tmp_path, make_pr())
    monkeypatch.setattr(cli, "make_runner", lambda *args: FakeRunner(RunResult("[]", {})))
    monkeypatch.setattr(cli, "TemporaryDirectory", recording)
    assert invoke() == 0
    assert seen and seen[0].get("ignore_cleanup_errors") is True


def test_review_cli_agent_removes_each_checkout_before_the_next_pr(tmp_path, monkeypatch):
    from pathlib import Path
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("C3_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("C3_MODEL_CLAUDE", "fixture-model")
    first, second = make_pr(number=1), make_pr(number=2, sha="c" * 40)
    write_pr(tmp_path, first)
    write_pr(tmp_path, second)
    save_json({"dataset": "D1", "evaluation": {"prs": 2},
               "selected_pr_ids": [first.pr_id, second.pr_id]},
              tmp_path / "prs" / "D1" / "_meta.json")

    def fake_checkout(url, sha, dest):
        Path(dest).mkdir(parents=True)
        (Path(dest) / "Main.java").write_text("class Main {}")
        return Path(dest)

    alive = []

    class Runner(FakeRunner):
        def run(self, system, user, workdir, allow_read_tools):
            alive.append([Path(w).exists() for _, _, w, _ in self.calls])
            return super().run(system, user, workdir, allow_read_tools)

    runner = Runner()
    monkeypatch.setattr(cli, "prepare_checkout", fake_checkout)
    monkeypatch.setattr(cli, "make_runner", lambda *args: runner)
    assert cli.main(["review", "--reviewer", "claude", "--mode", "agent",
                     "--runs", "1", "--dataset", "D1"]) == 0
    assert alive == [[], [False]]
