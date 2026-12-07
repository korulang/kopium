#!/usr/bin/env python3
"""
KopiumOrchestrator — content-free stop routing (Lars-ruled 2026-11-29).

tau2's stock orchestrator ends the simulation the moment the user
simulator emits ###STOP###: the stop message never reaches the agent,
so work the user asked for in writing but the agent has not finished
dies with the hang-up. This subclass passes the stop through like any
user message and holds the door open for ONE cleanup phase: the agent
acts until it answers without tool calls, or the step cap runs out.
Then the simulation closes as USER_STOP and evaluation reads the env
as the cleanup left it.

The hook is deliberately content-free: it knows nothing about
obligations, agendas, or what the cleanup should contain. That
semantic work belongs to the wire's own surface (the open-obligations
render and the hangup keyword guide); this only stops the orchestrator
from hanging up on the agent.
"""

from __future__ import annotations

from tau2.data_model.message import AssistantMessage
from tau2.orchestrator.orchestrator import Orchestrator, TerminationReason


class KopiumOrchestrator(Orchestrator):
    # Steps, not turns: a cleanup tool call costs two (agent, then env).
    # Ten steps is five round trips — generous for closing out, bounded
    # against an agent that cannot stop acting.
    CLEANUP_STEP_CAP = 10

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # None = no cleanup granted yet; int = cleanup steps remaining.
        self._cleanup_steps: int | None = None

    def step(self) -> None:
        was_done = self.done
        super().step()

        if self._cleanup_steps is None:
            if (
                not was_done
                and self.done
                and self.termination_reason == TerminationReason.USER_STOP
            ):
                # Pass the stop through: the message and routing the stock
                # step computed already point at the agent — all this hook
                # does is refuse to close the door before that turn runs.
                self.done = False
                self._cleanup_steps = self.CLEANUP_STEP_CAP
            return

        if self.done:
            # The agent ended it itself (###STOP### / transfer) — honor
            # whatever termination the stock step recorded.
            self._cleanup_steps = 0
            return

        self._cleanup_steps -= 1
        agent_quiet = isinstance(self.message, AssistantMessage) and not self.message.is_tool_call()
        if agent_quiet or self._cleanup_steps <= 0:
            self.done = True
            self.termination_reason = TerminationReason.USER_STOP
            self._cleanup_steps = 0
