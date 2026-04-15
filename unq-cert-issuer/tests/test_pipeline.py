from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_issuer.pipeline.context import (
    CertificateData,
    PipelineContext,
    PipelineError,
)
from unq_cert_issuer.pipeline.runner import PipelineRunner


class _PassAction:
    @property
    def name(self) -> str:
        return "pass_action"

    def execute(self, context: PipelineContext) -> PipelineContext:
        return context


class _FailAction:
    @property
    def name(self) -> str:
        return "fail_action"

    def execute(self, context: PipelineContext) -> PipelineContext:
        context.errors.append(PipelineError(action=self.name, message="boom"))
        return context


class _ExplodeAction:
    @property
    def name(self) -> str:
        return "explode_action"

    def execute(self, context: PipelineContext) -> PipelineContext:
        raise RuntimeError("unexpected error")


def test_pipeline_runs_all_actions():
    runner = PipelineRunner([_PassAction(), _PassAction()])
    ctx = PipelineContext()
    result = runner.run(ctx)
    assert len(result.completed_actions) == 2
    assert result.errors == []


def test_pipeline_stops_on_error():
    runner = PipelineRunner([_PassAction(), _FailAction(), _PassAction()])
    ctx = PipelineContext()
    result = runner.run(ctx)
    assert len(result.errors) == 1
    assert result.errors[0].action == "fail_action"
    # Only one pass_action should have completed (the one before fail)
    assert result.completed_actions.count("pass_action") == 1


def test_pipeline_catches_exceptions():
    runner = PipelineRunner([_PassAction(), _ExplodeAction()])
    ctx = PipelineContext()
    result = runner.run(ctx)
    assert len(result.errors) == 1
    assert result.errors[0].action == "explode_action"
    assert "unexpected error" in result.errors[0].message


def test_pipeline_empty_actions():
    runner = PipelineRunner([])
    ctx = PipelineContext()
    result = runner.run(ctx)
    assert result.errors == []
    assert result.completed_actions == []
