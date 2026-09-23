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


async def _skip_step(ctx):
    """A step that decides it does not apply to this certificate."""
    from unq_cert_verifier.models import StepResult
    return StepResult(name="skip_step", status=StepStatus.SKIP, message="not applicable")


async def test_runner_step_returned_skip_satisfies_dependents():
    """A step that RAN and returned SKIP does not block what depends on it.

    "Not applicable" is not a failure: the step ran and concluded there was
    nothing to check, so dependents must still run.
    """
    from unq_cert_verifier.models import StepResult
    runner = VerificationRunner([
        StepDefinition("skip_step", _skip_step, []),
        StepDefinition("dependent", _pass_step, ["skip_step"]),
    ])
    ctx = await runner.run(VerificationContext(certificate={}))
    assert ctx.steps[0].status == StepStatus.SKIP
    assert ctx.steps[1].status == StepStatus.PASS, "dependent must run after a step-returned SKIP"


async def test_runner_dependency_skip_still_blocks():
    """A step skipped for unmet dependencies must NOT satisfy its own dependents.

    That SKIP means the step never ran, so anything downstream of it lacks the
    data it would have produced. Distinguishing this from a step-returned SKIP
    is what keeps the cascade correct.
    """
    runner = VerificationRunner([
        StepDefinition("fail_step", _fail_step, []),
        StepDefinition("middle", _pass_step, ["fail_step"]),
        StepDefinition("last", _pass_step, ["middle"]),
    ])
    ctx = await runner.run(VerificationContext(certificate={}))
    assert ctx.steps[1].status == StepStatus.SKIP
    assert ctx.steps[2].status == StepStatus.SKIP, "a dependency-skip must keep blocking downstream"


async def test_verdict_ignores_step_returned_skip():
    """A not-applicable step must not make an otherwise valid certificate invalid."""
    runner = VerificationRunner([
        StepDefinition("skip_step", _skip_step, []),
        StepDefinition("dependent", _pass_step, ["skip_step"]),
    ])
    ctx = await runner.run(VerificationContext(certificate={}))
    assert ctx.all_passed is True


async def test_verdict_false_when_a_step_fails():
    runner = VerificationRunner([StepDefinition("fail_step", _fail_step, [])])
    ctx = await runner.run(VerificationContext(certificate={}))
    assert ctx.all_passed is False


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
