"""Explicit CLI/API backends and identity-scoped successful-result caching."""

import json
import hashlib
import os
import shutil
import subprocess
import tempfile
from dataclasses import asdict
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Protocol

from c3.cli_flags import (
    CLAUDE_DIFF_ONLY, CLAUDE_AGENT_READONLY, CLAUDE_JSON_OUTPUT, CLAUDE_STREAM_OUTPUT,
    CODEX_AGENT_READONLY, CODEX_DIFF_ONLY, CODEX_JSON_OUTPUT,
)
from c3.config import ReviewerSpec, Settings
from c3.jsonutil import extract_json


@dataclass
class RunResult:
    text: str
    meta: dict
    error: str | None = None


class Runner(Protocol):
    def run(self, system: str, user: str, workdir: Path | None,
            allow_read_tools: bool) -> RunResult: ...


CLAUDE_READ_TOOLS = frozenset({'Read', 'Glob', 'Grep'})


def _claude_tool_calls(events: list[dict]) -> list[dict]:
    calls = []
    for event in events:
        if event.get('type') != 'assistant':
            continue
        for block in (event.get('message') or {}).get('content') or []:
            if isinstance(block, dict) and block.get('type') == 'tool_use':
                calls.append(block)
    return calls


def _outside_snapshot(call: dict, workdir: Path) -> bool:
    """True when a tool call is not a read-only tool or points outside ``workdir``."""
    if call.get('name') not in CLAUDE_READ_TOOLS:
        return True
    inputs = call.get('input') or {}
    keys = ['file_path', 'path'] + (['pattern'] if call.get('name') == 'Glob' else [])
    root = workdir.resolve()
    for key in keys:
        value = inputs.get(key)
        if not isinstance(value, str) or not value:
            continue
        target = Path(value)
        if not target.is_absolute():
            target = root / target
        if not target.resolve().is_relative_to(root):
            return True
    return False


class ClaudeCliRunner:
    def __init__(self, spec: ReviewerSpec, exec_fn=subprocess.run, *, timeout: float = 300,
                 executable: str = 'claude'):
        self.spec, self.exec_fn, self.timeout, self.executable = spec, exec_fn, timeout, executable
        self.tool_version = None

    def run(self, system, user, workdir, allow_read_tools):
        flags = (CLAUDE_AGENT_READONLY + CLAUDE_STREAM_OUTPUT if allow_read_tools
                 else CLAUDE_DIFF_ONLY + CLAUDE_JSON_OUTPUT)
        argv = [self.executable, '-p', '--model', self.spec.model, '--system-prompt', system, *flags]
        meta = dict(tool='claude', tool_version=self.tool_version, model=self.spec.model,
                    argv=argv, started_at=datetime.now(timezone.utc).isoformat(), usage=None)
        try:
            if self.tool_version is None:
                version = self.exec_fn([self.executable, '--version'], capture_output=True,
                                       text=True, encoding='utf-8', errors='replace', timeout=15)
                if version.returncode:
                    return RunResult('', meta, 'preflight: CLI version check failed')
                self.tool_version = version.stdout.strip()
            meta['tool_version'] = self.tool_version
            result = self.exec_fn(argv, input=user, cwd=workdir, capture_output=True,
                                  text=True, encoding='utf-8', errors='replace', timeout=self.timeout)
            meta.update(exit_code=result.returncode, stderr=result.stderr, stdout=result.stdout)
            if result.returncode:
                return RunResult('', meta, f'cli_failure: exit {result.returncode}')
            if allow_read_tools:
                events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
                if not all(isinstance(event, dict) for event in events):
                    raise ValueError('Expected stream-json event objects')
                calls = _claude_tool_calls(events)
                meta['tool_calls'] = len(calls)
                rejected = [call for call in calls if _outside_snapshot(call, Path(workdir))]
                if rejected:
                    meta['rejected_tool_calls'] = rejected
                    return RunResult('', meta, 'tool_use: outside_snapshot')
                envelope = next((e for e in reversed(events) if e.get('type') == 'result'), None)
            else:
                envelope = json.loads(result.stdout)
            if not isinstance(envelope, dict):
                raise ValueError('Expected CLI result object')
            if envelope.get('type') != 'result':
                raise ValueError('Missing final result envelope')
            meta['usage'] = envelope.get('usage')
            if envelope.get('is_error') or envelope.get('subtype', 'success') != 'success':
                return RunResult('', meta, 'cli_failure: unsuccessful result envelope')
            payload = envelope.get('structured_output')
            text = json.dumps(payload, ensure_ascii=False) if payload is not None else envelope['result']
            if not isinstance(text, str):
                raise ValueError('Final result payload must be text')
            extract_json(text)
            return RunResult(text, meta)
        except subprocess.TimeoutExpired:
            return RunResult('', meta, 'timeout: CLI exceeded configured deadline')
        except OSError as exc:
            return RunResult('', meta, f'preflight: {type(exc).__name__}')
        except (ValueError, KeyError, TypeError) as exc:
            return RunResult('', meta, f'parse_error: {exc}')


CODEX_ALLOWED_ITEM_TYPES = frozenset({'agent_message', 'reasoning', 'todo_list'})
CODEX_KNOWN_EVENT_TYPES = frozenset({'thread.started', 'turn.started', 'turn.completed'})
CODEX_NO_TOOLS_NOTE = ('Do not run commands, read files, or use any tool. '
                       'Everything you need is in this message.')


class CodexCliRunner:
    def __init__(self, spec: ReviewerSpec, exec_fn=subprocess.run, *, timeout: float = 900,
                 executable: str = 'codex'):
        self.spec, self.exec_fn, self.timeout, self.executable = spec, exec_fn, timeout, executable
        self.tool_version = None

    def run(self, system, user, workdir, allow_read_tools):
        if allow_read_tools:
            return self._run(system, user, workdir, True)
        if workdir is None:
            with tempfile.TemporaryDirectory(prefix='c3-codex-') as empty:
                return self._run(system, user, Path(empty), False)
        return self._run(system, user, workdir, False)

    def _run(self, system, user, workdir, allow_read_tools):
        flags = CODEX_AGENT_READONLY if allow_read_tools else CODEX_DIFF_ONLY
        argv = [self.executable, '--no-daemon', 'exec', '--model', self.spec.model,
                *flags, *CODEX_JSON_OUTPUT, '-']
        meta = dict(tool='codex', tool_version=self.tool_version, model=self.spec.model,
                    argv=argv, started_at=datetime.now(timezone.utc).isoformat(), usage=None)
        if workdir is None:
            return RunResult('', meta, 'preflight: agent mode requires a snapshot workdir')
        if not allow_read_tools:
            meta['tool_items'] = []
            if any(Path(workdir).iterdir()):
                return RunResult('', meta, 'preflight: diff-only workdir must be empty')
        prompt = system + '\n\n' + user
        if not allow_read_tools:
            prompt += '\n\n' + CODEX_NO_TOOLS_NOTE
        try:
            if self.tool_version is None:
                version = self.exec_fn([self.executable, '--version'], capture_output=True,
                                       text=True, encoding='utf-8', errors='replace', timeout=15)
                if version.returncode:
                    return RunResult('', meta, 'preflight: CLI version check failed')
                self.tool_version = version.stdout.strip()
            meta['tool_version'] = self.tool_version
            result = self.exec_fn(argv, input=prompt, cwd=workdir,
                                  capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=self.timeout)
            meta.update(exit_code=result.returncode, stderr=result.stderr, stdout=result.stdout)
            if result.returncode:
                return RunResult('', meta, f'cli_failure: exit {result.returncode}')
            final, completed, tool_items = None, False, set()
            for line in result.stdout.splitlines():
                event = json.loads(line)
                if event.get('type') in {'error', 'turn.failed'}:
                    return RunResult('', meta, 'cli_failure: error event')
                kind = str(event.get('type'))
                if not kind.startswith('item.') and kind not in CODEX_KNOWN_EVENT_TYPES:
                    tool_items.add(f'event:{kind}')
                if kind.startswith('item.'):
                    item = event.get('item', {})
                    if item.get('type') not in CODEX_ALLOWED_ITEM_TYPES:
                        tool_items.add(str(item.get('type')))
                    if event['type'] == 'item.completed' and item.get('type') == 'agent_message':
                        final = item.get('text')
                if event.get('type') == 'turn.completed':
                    completed = True
                    meta['usage'] = event.get('usage')
            if not allow_read_tools:
                meta['tool_items'] = sorted(tool_items)
                if tool_items:
                    return RunResult('', meta, 'tool_use: ' + ','.join(sorted(tool_items)))
            if not completed or not isinstance(final, str):
                raise ValueError('Missing completed turn or final agent message')
            extract_json(final)
            return RunResult(final, meta)
        except subprocess.TimeoutExpired:
            return RunResult('', meta, 'timeout: CLI exceeded configured deadline')
        except OSError as exc:
            return RunResult('', meta, f'preflight: {type(exc).__name__}')
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            return RunResult('', meta, f'parse_error: {exc}')


class OpenAIApiRunner:
    base_url = None
    tool = 'openai_api'

    def __init__(self, spec: ReviewerSpec, api_key: str | None, client=None):
        self.spec = spec
        if client is None:
            if not api_key:
                raise ValueError(f'{self.tool} requires an API key')
            from openai import OpenAI
            client = OpenAI(api_key=api_key, base_url=self.base_url, timeout=300, max_retries=0)
        self.client = client
        self.tool_version = package_version('openai')

    def run(self, system, user, workdir, allow_read_tools):
        if allow_read_tools:
            raise ValueError('API runner does not support agent mode')
        meta = dict(tool=self.tool, tool_version=self.tool_version, model=self.spec.model,
                    argv=[], started_at=datetime.now(timezone.utc).isoformat(), usage=None)
        try:
            response = self.client.chat.completions.create(
                model=self.spec.model, messages=[{'role': 'system', 'content': system},
                                                 {'role': 'user', 'content': user}])
            text = response.choices[0].message.content
            meta['usage'] = response.usage.model_dump() if response.usage is not None else None
            meta['resolved_model'] = response.model
            extract_json(text)
            return RunResult(text, meta)
        except (ValueError, TypeError, IndexError, AttributeError) as exc:
            return RunResult('', meta, f'parse_error: {type(exc).__name__}')
        except Exception as exc:
            # Provider exception messages may contain request or authentication data.
            return RunResult('', meta, f'api_error: {type(exc).__name__}')


class DeepSeekApiRunner(OpenAIApiRunner):
    base_url = 'https://api.deepseek.com'
    tool = 'deepseek_api'


def _cli_path(name: str, env_var: str) -> str:
    """Resolve a CLI binary; Windows .cmd/.bat shims would mangle multi-line arguments."""
    override = os.environ.get(env_var, '').strip()
    if override:
        return override
    found = shutil.which(name) or name
    if found.lower().endswith(('.cmd', '.bat')):
        raise ValueError(f'{name} resolves to a {Path(found).suffix} shim ({found}); '
                         f'set {env_var} to the real executable')
    return found


def make_runner(name: str, settings: Settings) -> Runner:
    spec = settings.reviewers[name]
    if not spec.model.strip():
        raise ValueError(f'Explicit model required for reviewer {name}')
    if spec.backend == 'claude_cli':
        return ClaudeCliRunner(spec, executable=_cli_path('claude', 'C3_CLAUDE_BIN'))
    if spec.backend == 'codex_cli':
        return CodexCliRunner(spec, executable=_cli_path('codex', 'C3_CODEX_BIN'))
    if spec.backend == 'deepseek_api':
        return DeepSeekApiRunner(spec, settings.deepseek_api_key)
    if spec.backend == 'openai_api':
        return OpenAIApiRunner(spec, settings.openai_api_key)
    raise ValueError(f'Unknown backend: {spec.backend}')


class CachedRunner:
    """Cache only explicitly identified repetitions; unscoped calls bypass it.

    ``context`` must identify all supplied context, including the immutable
    repository revision/snapshot in agent mode. ``attempt_idx`` identifies one
    retry; changing it never reuses another attempt's output.
    """

    def __init__(self, inner: Runner, cache_dir: Path, tag: str):
        self.inner, self.cache_dir, self.tag = inner, Path(cache_dir), tag
        self.cache_context = None

    def with_context(self, *, run_idx: int, attempt_idx: int, context: str,
                     model: str, tool_version: str):
        if (isinstance(run_idx, bool) or not isinstance(run_idx, int) or run_idx < 0
                or isinstance(attempt_idx, bool) or not isinstance(attempt_idx, int) or attempt_idx < 0):
            raise ValueError('run_idx and attempt_idx must be nonnegative integers')
        if not all(isinstance(v, str) and v.strip() for v in (context, model, tool_version)):
            raise ValueError('context, model and tool_version are required')
        spec = getattr(self.inner, 'spec', None)
        if spec is not None and spec.model != model:
            raise ValueError('Cache model must match runner model')
        scoped = CachedRunner(self.inner, self.cache_dir, self.tag)
        scoped.cache_context = dict(run_idx=run_idx, attempt_idx=attempt_idx,
                                    context=context, model=model, tool_version=tool_version)
        return scoped

    def run(self, system, user, workdir, allow_read_tools):
        if self.cache_context is None:
            return self.inner.run(system, user, workdir, allow_read_tools)
        spec = getattr(self.inner, 'spec', None)
        identity = dict(
            cache_version=1, runner_version='c3-runners-v2', tag=self.tag,
            runner=type(self.inner).__name__, timeout=getattr(self.inner, 'timeout', None),
            reviewer=asdict(spec) if spec is not None else None,
            **self.cache_context, system=system, user=user, allow_read_tools=allow_read_tools,
            workdir=str(Path(workdir).resolve()) if workdir is not None else None,
        )
        key = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        path = self.cache_dir / f'{key}.json'
        try:
            cached = json.loads(path.read_text(encoding='utf-8'))
            if (cached['identity'] == identity and cached['error'] is None
                    and isinstance(cached['text'], str) and isinstance(cached['meta'], dict)):
                return RunResult(cached['text'], {**cached['meta'], 'cache_hit': True}, None)
        except (OSError, ValueError, KeyError, TypeError):
            pass
        result = self.inner.run(system, user, workdir, allow_read_tools)
        result.meta = {**result.meta, 'cache_context': dict(self.cache_context), 'cache_hit': False}
        if result.error is None:
            actual_version = result.meta.get('tool_version')
            if actual_version is not None and actual_version != self.cache_context['tool_version']:
                result.meta['cache_skipped'] = 'tool_version differs from cache context'
                return result
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            record = dict(identity=identity, **asdict(result))
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                                 dir=self.cache_dir, delete=False) as handle:
                    temporary = handle.name
                    json.dump(record, handle, ensure_ascii=False)
                os.replace(temporary, path)
            finally:
                if temporary is not None:
                    Path(temporary).unlink(missing_ok=True)
        return result
