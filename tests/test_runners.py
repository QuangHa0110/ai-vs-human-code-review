import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from c3.config import ReviewerSpec
from c3.runners import (
    ClaudeCliRunner, CodexCliRunner, DeepSeekApiRunner, OpenAIApiRunner,
    make_runner, CachedRunner, RunResult, CODEX_NO_TOOLS_NOTE,
)
from c3.config import Settings


def test_claude_diff_uses_no_tools_and_parses_result():
    calls = []

    def execute(argv, **kwargs):
        calls.append((argv, kwargs))
        if '--version' in argv:
            return SimpleNamespace(returncode=0, stdout='2.1.330\n', stderr='')
        return SimpleNamespace(returncode=0, stdout=json.dumps({
            'type': 'result', 'subtype': 'success', 'is_error': False,
            'result': '[{"comment":"bug"}]', 'usage': {'input_tokens': 12},
        }), stderr='')

    result = ClaudeCliRunner(ReviewerSpec('claude', 'claude_cli', 'pinned'), execute).run(
        'Review code', 'diff text', None, False)
    assert result.error is None
    assert json.loads(result.text) == [{'comment': 'bug'}]
    argv, kwargs = calls[-1]
    assert argv[argv.index('--tools') + 1] == ''
    assert argv[argv.index('--model') + 1] == 'pinned'
    assert '--safe-mode' in argv and '--strict-mcp-config' in argv
    assert kwargs['input'] == 'diff text'
    assert result.meta['tool_version'] == '2.1.330'
    assert result.meta['usage'] == {'input_tokens': 12}


def _codex_exec(events, seen=None):
    def execute(argv, **kwargs):
        if '--version' in argv:
            return SimpleNamespace(returncode=0, stdout='codex-cli 0.172.0', stderr='')
        if seen is not None:
            cwd = kwargs.get('cwd')
            seen.update(argv=argv, input=kwargs.get('input'), cwd=cwd,
                        listing=sorted(os.listdir(cwd)) if cwd is not None else None)
        return SimpleNamespace(returncode=0, stdout='\n'.join(map(json.dumps, events)), stderr='')
    return execute


def _final(*items):
    return [{'type': 'thread.started', 'thread_id': '1'}, *items,
            {'type': 'item.completed', 'item': {'type': 'agent_message', 'text': '[]'}},
            {'type': 'turn.completed', 'usage': {'input_tokens': 4}}]


def _codex_diff(events, workdir, seen=None):
    return CodexCliRunner(ReviewerSpec('gpt', 'codex_cli', 'pinned'), _codex_exec(events, seen)).run(
        'system', 'diff', workdir, False)


def test_codex_diff_only_accepts_clean_log(tmp_path):
    seen = {}
    result = _codex_diff(_final({'type': 'item.completed', 'item': {'type': 'reasoning', 'text': 'x'}}),
                         tmp_path, seen)
    assert result.error is None and result.text == '[]'
    assert seen['argv'][seen['argv'].index('--sandbox') + 1] == 'read-only'
    assert seen['input'].endswith(CODEX_NO_TOOLS_NOTE)
    assert result.meta['tool_items'] == []


def test_codex_diff_only_rejects_completed_command(tmp_path):
    result = _codex_diff(_final({'type': 'item.completed', 'item': {'type': 'command_execution'}}), tmp_path)
    assert result.error == 'tool_use: command_execution'
    assert result.meta['tool_items'] == ['command_execution']


def test_codex_diff_only_rejects_started_tool_item(tmp_path):
    result = _codex_diff(_final({'type': 'item.started', 'item': {'type': 'file_change'}}), tmp_path)
    assert result.error == 'tool_use: file_change'


def test_codex_diff_only_rejects_unknown_item_type(tmp_path):
    result = _codex_diff(_final({'type': 'item.completed', 'item': {'type': 'web_search'}},
                                {'type': 'item.completed', 'item': {'type': 'some_new_tool'}}), tmp_path)
    assert result.error == 'tool_use: some_new_tool,web_search'


def test_codex_diff_only_none_workdir_uses_fresh_empty_dir():
    seen = {}
    result = _codex_diff(_final(), None, seen)
    assert result.error is None
    cwd = Path(seen['cwd'])
    assert cwd.name.startswith('c3-codex-')
    assert seen['listing'] == []
    assert cwd.resolve() != Path.cwd().resolve()
    assert not cwd.exists()


def test_codex_diff_only_rejects_nonempty_workdir(tmp_path):
    (tmp_path / 'x').write_text('1')
    seen = {}
    result = _codex_diff(_final(), tmp_path, seen)
    assert result.error == 'preflight: diff-only workdir must be empty'
    assert 'argv' not in seen


def test_cache_identity_uses_runner_version_v2(tmp_path):
    class Fake:
        def run(self, *args):
            return RunResult('[]', {})
    CachedRunner(Fake(), tmp_path, 'tag').with_context(
        run_idx=0, attempt_idx=0, context='c', model='m', tool_version='v').run('s', 'u', None, False)
    record = json.loads(next(tmp_path.glob('*.json')).read_text(encoding='utf-8'))
    assert record['identity']['runner_version'] == 'c3-runners-v2'


def test_codex_agent_parses_final_message_from_jsonl(tmp_path):
    calls = []
    def execute(argv, **kwargs):
        calls.append((argv, kwargs))
        if '--version' in argv:
            return SimpleNamespace(returncode=0, stdout='codex-cli 0.166.0', stderr='')
        events = [
            {'type': 'thread.started', 'thread_id': '123'},
            {'type': 'item.completed', 'item': {'type': 'agent_message', 'text': '[]'}},
            {'type': 'turn.completed', 'usage': {'input_tokens': 4}},
        ]
        return SimpleNamespace(returncode=0, stdout='\n'.join(map(json.dumps, events)), stderr='')
    result = CodexCliRunner(ReviewerSpec('gpt', 'codex_cli', 'pinned'), execute).run(
        'system', 'diff', tmp_path, True)
    assert result.error is None
    assert result.text == '[]'
    argv, kwargs = calls[-1]
    assert argv[argv.index('--sandbox') + 1] == 'read-only'
    assert argv[argv.index('--model') + 1] == 'pinned'
    assert kwargs['cwd'] == tmp_path
    assert result.meta['usage'] == {'input_tokens': 4}


@pytest.mark.parametrize('runner_type', [DeepSeekApiRunner, OpenAIApiRunner])
def test_api_payload_usage_error_and_agent_rejection(runner_type):
    calls = []
    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='[]'))],
            usage=SimpleNamespace(model_dump=lambda: {'prompt_tokens': 3}), model='resolved')
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    runner = runner_type(ReviewerSpec('api', 'openai_api', 'pinned'), 'unused', client)
    with pytest.raises(ValueError, match='agent'):
        runner.run('system', 'user', None, True)
    assert not calls
    result = runner.run('system', 'user', None, False)
    assert result.error is None and result.text == '[]'
    assert result.meta['usage'] == {'prompt_tokens': 3}
    assert calls[0]['messages'] == [
        {'role': 'system', 'content': 'system'}, {'role': 'user', 'content': 'user'}]
    def fail(**kwargs):
        raise RuntimeError('secret must not leak')
    client.chat.completions.create = fail
    error = runner.run('system', 'user', None, False)
    assert 'api_error' in error.error
    assert 'secret' not in error.error


def test_make_runner_does_not_silently_fallback(monkeypatch):
    settings = Settings()
    settings.reviewers['gpt'].model = 'pinned'
    # On Windows PATH can resolve the npm .cmd shim, which is deliberately
    # rejected by _cli_path. Pin the executable in this unit test instead.
    monkeypatch.setenv('C3_CODEX_BIN', 'codex-test-executable')
    assert isinstance(make_runner('gpt', settings), CodexCliRunner)
    settings.reviewers['gpt'].backend = 'openai_api'
    with pytest.raises(ValueError, match='API key'):
        make_runner('gpt', settings)


def test_cache_hit_and_identity_isolation(tmp_path):
    class Fake:
        calls = 0
        def run(self, *args):
            self.calls += 1
            return RunResult('[]', {'tool': 'fake'})
    inner = Fake()
    cache = CachedRunner(inner, tmp_path, 'experiment')
    context = dict(run_idx=0, attempt_idx=0, context='snapshot-abc', model='pinned', tool_version='v1')
    scoped = cache.with_context(**context)
    assert scoped.run('s', 'u', None, False).error is None
    assert scoped.run('s', 'u', None, False).meta['cache_hit'] is True
    assert inner.calls == 1
    for key, value in [('run_idx', 1), ('attempt_idx', 1), ('context', 'other'),
                       ('model', 'other'), ('tool_version', 'v2')]:
        cache.with_context(**{**context, key: value}).run('s', 'u', None, False)
    assert inner.calls == 6
    # Unscoped callers keep Runner compatibility without unsafe cache reuse.
    cache.run('s', 'u', None, False)
    cache.run('s', 'u', None, False)
    assert inner.calls == 8


def test_cache_errors_are_not_stored_and_corrupt_cache_is_recomputed(tmp_path):
    class Fake:
        calls = 0
        def run(self, *args):
            self.calls += 1
            return RunResult('[]', {}, 'transient' if self.calls == 1 else None)
    inner = Fake()
    scoped = CachedRunner(inner, tmp_path, 'tag').with_context(
        run_idx=0, attempt_idx=0, context='diff', model='pinned', tool_version='v1')
    assert scoped.run('s', 'u', None, False).error == 'transient'
    assert not list(tmp_path.glob('*.json'))
    assert scoped.run('s', 'u', None, False).error is None
    next(tmp_path.glob('*.json')).write_text('{broken', encoding='utf-8')
    assert scoped.run('s', 'u', None, False).error is None
    assert inner.calls == 3


@pytest.mark.parametrize('runner_type', [ClaudeCliRunner, CodexCliRunner])
@pytest.mark.parametrize('failure', ['exit', 'invalid_json', 'timeout', 'error_envelope', 'no_final'])
def test_cli_failures_return_errors(runner_type, failure, tmp_path):
    def execute(argv, **kwargs):
        if '--version' in argv:
            return SimpleNamespace(returncode=0, stdout='v1', stderr='')
        if failure == 'timeout':
            raise subprocess.TimeoutExpired(argv, kwargs['timeout'])
        if failure == 'exit':
            return SimpleNamespace(returncode=1, stdout='', stderr='denied')
        if failure == 'invalid_json':
            output = 'not json'
        elif runner_type is ClaudeCliRunner:
            output = json.dumps({'is_error': True, 'result': '[]'} if failure == 'error_envelope'
                                else {'type': 'system', 'result': '[]'})
        else:
            output = json.dumps({'type': 'turn.failed'} if failure == 'error_envelope'
                                else {'type': 'turn.completed'})
        return SimpleNamespace(returncode=0, stdout=output, stderr='')
    runner = runner_type(ReviewerSpec('cli', 'claude_cli', 'pinned'), execute)
    result = runner.run('s', 'u', tmp_path, True)
    assert result.error is not None


def test_claude_agent_uses_read_tools_and_snapshot(tmp_path):
    calls = []
    def execute(argv, **kwargs):
        calls.append((argv, kwargs))
        return SimpleNamespace(returncode=0, stderr='', stdout='v1' if '--version' in argv
                               else '{"type":"result","result":"[]"}')
    runner = ClaudeCliRunner(ReviewerSpec('claude', 'claude_cli', 'pinned'), execute)
    assert runner.run('s', 'u', tmp_path, True).error is None
    assert runner.run('s', 'u', tmp_path, True).error is None
    assert len([argv for argv, _ in calls if '--version' in argv]) == 1
    argv, kwargs = calls[-1]
    assert argv[argv.index('--tools') + 1] == 'Read,Glob,Grep'
    assert kwargs['cwd'] == tmp_path


def test_claude_structured_output_is_unwrapped():
    def execute(argv, **kwargs):
        return SimpleNamespace(returncode=0, stderr='', stdout='v1' if '--version' in argv else
                               '{"type":"result","structured_output":{"comments":[]}}')
    result = ClaudeCliRunner(ReviewerSpec('claude', 'claude_cli', 'pinned'), execute).run(
        's', 'u', None, False)
    assert json.loads(result.text) == {'comments': []}


@pytest.mark.parametrize('payload', [None, 7, False, {}, []])
def test_claude_nonstring_result_returns_parse_error(payload):
    def execute(argv, **kwargs):
        output = 'v1' if '--version' in argv else json.dumps({'type': 'result', 'result': payload})
        return SimpleNamespace(returncode=0, stderr='', stdout=output)
    result = ClaudeCliRunner(ReviewerSpec('claude', 'claude_cli', 'pinned'), execute).run(
        's', 'u', None, False)
    assert result.error is not None and result.error.startswith('parse_error:')


@pytest.mark.parametrize('structured', [{}, []])
def test_claude_structured_payload_takes_precedence_over_null_result(structured):
    def execute(argv, **kwargs):
        output = 'v1' if '--version' in argv else json.dumps(
            {'type': 'result', 'result': None, 'structured_output': structured})
        return SimpleNamespace(returncode=0, stderr='', stdout=output)
    result = ClaudeCliRunner(ReviewerSpec('claude', 'claude_cli', 'pinned'), execute).run(
        's', 'u', None, False)
    assert result.error is None
    assert json.loads(result.text) == structured


def test_cache_records_identity_and_skips_mismatched_versions(tmp_path):
    class Fake:
        def run(self, *args):
            return RunResult('[]', {'tool_version': 'actual'})
    scoped = CachedRunner(Fake(), tmp_path, 'tag').with_context(
        run_idx=2, attempt_idx=1, context='snapshot', model='pinned', tool_version='expected')
    result = scoped.run('s', 'u', None, False)
    assert result.error is None
    assert result.meta['cache_context']['run_idx'] == 2
    assert result.meta['cache_skipped']
    assert not list(tmp_path.glob('*.json'))


def test_claude_flags_only_use_supported_options():
    from c3.cli_flags import CLAUDE_DIFF_ONLY, CLAUDE_AGENT_READONLY
    for flags in (CLAUDE_DIFF_ONLY, CLAUDE_AGENT_READONLY):
        assert "--restricted" not in flags
        assert "--permission-prompts" not in flags
        assert flags[flags.index("--tools") + 1] in {"", "Read,Glob,Grep"}


def test_codex_diff_only_skips_git_repo_check(tmp_path):
    seen = {}
    assert _codex_diff(_final(), tmp_path, seen).error is None
    assert '--skip-git-repo-check' in seen['argv']
    from c3.cli_flags import CODEX_AGENT_READONLY
    assert '--skip-git-repo-check' not in CODEX_AGENT_READONLY


def test_codex_diff_only_inspects_item_updated(tmp_path):
    result = _codex_diff(_final({'type': 'item.updated', 'item': {'type': 'command_execution'}}), tmp_path)
    assert result.error == 'tool_use: command_execution'


def test_codex_diff_only_rejects_unknown_event_type(tmp_path):
    result = _codex_diff(_final({'type': 'exec_command_begin', 'command': 'cat x'}), tmp_path)
    assert result.error == 'tool_use: event:exec_command_begin'


def _claude_stream(*blocks):
    events = [{'type': 'system', 'subtype': 'init'}]
    for block in blocks:
        events.append({'type': 'assistant', 'message': {'content': [block]}})
    events.append({'type': 'result', 'subtype': 'success', 'is_error': False, 'result': '[]'})
    def execute(argv, **kwargs):
        if '--version' in argv:
            return SimpleNamespace(returncode=0, stdout='2.1.195', stderr='')
        execute.argv = argv
        return SimpleNamespace(returncode=0, stdout='\n'.join(map(json.dumps, events)), stderr='')
    return execute


def _read(name, **inputs):
    return {'type': 'tool_use', 'name': name, 'input': inputs}


def test_claude_agent_streams_and_accepts_reads_inside_snapshot(tmp_path):
    execute = _claude_stream(_read('Read', file_path=str(tmp_path / 'A.java')),
                             _read('Glob', pattern='src/**/*.java'),
                             _read('Grep', pattern='class .*', path='src'))
    result = ClaudeCliRunner(ReviewerSpec('claude', 'claude_cli', 'pinned'), execute).run(
        's', 'u', tmp_path, True)
    assert result.error is None and result.text == '[]'
    assert execute.argv[execute.argv.index('--output-format') + 1] == 'stream-json'
    assert '--verbose' in execute.argv
    assert result.meta['tool_calls'] == 3


@pytest.mark.parametrize('block', [
    _read('Read', file_path='/etc/passwd'),
    _read('Read', file_path='../data/prs/D1/x.json'),
    _read('Glob', pattern='../../**/*.json'),
    _read('Grep', pattern='x', path='/'),
    _read('Bash', command='ls'),
])
def test_claude_agent_rejects_tools_outside_snapshot(tmp_path, block):
    result = ClaudeCliRunner(ReviewerSpec('claude', 'claude_cli', 'pinned'), _claude_stream(block)).run(
        's', 'u', tmp_path, True)
    assert result.error == 'tool_use: outside_snapshot'
    assert result.meta['rejected_tool_calls'] == [block]


def test_cli_path_uses_env_override(monkeypatch):
    from c3.runners import _cli_path
    monkeypatch.setenv('C3_CLAUDE_BIN', 'X:/tools/claude.exe')
    assert _cli_path('claude', 'C3_CLAUDE_BIN') == 'X:/tools/claude.exe'


def test_cli_path_rejects_cmd_shim(monkeypatch):
    import c3.runners as runners
    monkeypatch.delenv('C3_CLAUDE_BIN', raising=False)
    monkeypatch.setattr(runners.shutil, 'which', lambda name: r'C:\npm\claude.CMD')
    with pytest.raises(ValueError, match='C3_CLAUDE_BIN'):
        runners._cli_path('claude', 'C3_CLAUDE_BIN')


@pytest.mark.parametrize('runner_type', [ClaudeCliRunner, CodexCliRunner])
def test_runner_uses_configured_executable(runner_type, tmp_path):
    calls = []
    def execute(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=1, stdout='', stderr='')
    runner_type(ReviewerSpec('x', 'claude_cli', 'pinned'), execute, executable='X:/bin/tool.exe').run(
        's', 'u', tmp_path, True)
    assert calls and all(argv[0] == 'X:/bin/tool.exe' for argv in calls)


@pytest.mark.parametrize('runner_type', [ClaudeCliRunner, CodexCliRunner])
def test_cli_runners_use_utf8_pipes(runner_type, tmp_path):
    calls = []
    def execute(argv, **kwargs):
        calls.append(kwargs)
        return SimpleNamespace(returncode=1, stdout='', stderr='')
    runner_type(ReviewerSpec('x', 'claude_cli', 'pinned'), execute).run('s', 'diff → ü', tmp_path, True)
    assert calls and all(kwargs.get('encoding') == 'utf-8' for kwargs in calls)
    assert all(kwargs.get('errors') == 'replace' for kwargs in calls)
