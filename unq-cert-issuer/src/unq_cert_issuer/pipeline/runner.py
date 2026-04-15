from __future__ import annotations

import logging
import traceback
from typing import Sequence

from .action import Action
from .context import PipelineContext, PipelineError

logger = logging.getLogger("unq_cert_issuer.pipeline")


class PipelineRunner:
    def __init__(self, actions: Sequence[Action]) -> None:
        self.actions = list(actions)

    def run(self, context: PipelineContext) -> PipelineContext:
        for action in self.actions:
            logger.info("Running action: %s", action.name)
            try:
                context = action.execute(context)
            except Exception as exc:
                logger.error("Action %s failed: %s", action.name, exc)
                context.errors.append(
                    PipelineError(
                        action=action.name,
                        message=str(exc),
                        detail=traceback.format_exc(),
                    )
                )
            if context.errors:
                logger.error("Pipeline stopped at action: %s", action.name)
                return context
            context.completed_actions.append(action.name)
            logger.info("Completed action: %s", action.name)
        return context
