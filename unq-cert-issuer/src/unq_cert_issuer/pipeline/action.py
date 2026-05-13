from __future__ import annotations

from typing import Protocol, runtime_checkable

from .context import PipelineContext


@runtime_checkable
class Action(Protocol):
    """A single step in the certificate issuance pipeline."""

    @property
    def name(self) -> str: ...

    def execute(self, context: PipelineContext) -> PipelineContext: ...
