from __future__ import annotations

import pytest

from unq_cert_verifier.models import StepStatus
from unq_cert_verifier.context import VerificationContext
from unq_cert_verifier.verifier import VerificationRunner, StepDefinition


async def _pass_step(ctx):
    from unq_cert_verifier.models import StepResult
    return StepResult(name="pass_step", status=StepStatus.PASS)


async def _fail_step(ctx):
    from unq_cert_verifier.models import StepResult
    return StepResult(name="fail_step", status=StepStatus.FAIL, message="boom")


async def test_runner_all_pass():
    runner = VerificationRunner([
        StepDefinition("step_a", _pass_step, []),
        StepDefinition("step_b", _pass_step, ["step_a"]),
    ])
    ctx = await runner.run(VerificationContext())
    assert len(ctx.steps) == 2
    assert all(s.status == StepStatus.PASS for s in ctx.steps)
    assert ctx.all_passed


async def test_runner_skip_on_dependency_fail():
    runner = VerificationRunner([
        StepDefinition("step_a", _fail_step, []),
        StepDefinition("step_b", _pass_step, ["step_a"]),
    ])
    ctx = await runner.run(VerificationContext())
    assert ctx.steps[0].status == StepStatus.FAIL
    assert ctx.steps[1].status == StepStatus.SKIP
    assert not ctx.all_passed


async def test_runner_independent_steps_still_run():
    runner = VerificationRunner([
        StepDefinition("step_a", _fail_step, []),
        StepDefinition("step_b", _pass_step, []),  # no dependency on step_a
    ])
    ctx = await runner.run(VerificationContext())
    assert ctx.steps[0].status == StepStatus.FAIL
    assert ctx.steps[1].status == StepStatus.PASS


async def test_runner_parse_step_real(signed_cert):
    from unq_cert_verifier.steps.s01_parse_certificate import parse_certificate

    runner = VerificationRunner([
        StepDefinition("Parse certificate", parse_certificate, []),
    ])
    ctx = VerificationContext(certificate=signed_cert)
    ctx = await runner.run(ctx)
    assert ctx.steps[0].status == StepStatus.PASS
    assert ctx.proof_object is not None
    assert ctx.cert_without_proof is not None
    assert "proof" not in ctx.cert_without_proof


def test_local_transaction_url_keeps_microsite_route():
    from unq_cert_verifier.routes import _local_transaction_url

    assert _local_transaction_url("abc123") == "/transactions/0xabc123"
    assert _local_transaction_url("0xabc123") == "/transactions/0xabc123"
