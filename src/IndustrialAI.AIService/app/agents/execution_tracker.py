
import asyncio
import logging
import time
from datetime import datetime, timezone
from threading import Lock
from typing import Any

from app.models.agent_models import (
    SpecializedAgentExecution,
    ToolExecutionResponse,
)


logger = logging.getLogger(__name__)


class AgentExecutionTracker:
    """
    Tracks execution lifecycle, timestamps, duration and errors
    for specialist agents and their tools.

    Supports automatic retries for transient tool failures.
    """

    def __init__(
        self,
        max_attempts: int = 3,
        initial_retry_delay: float = 1.0,
        max_retry_delay: float = 5.0,
        retryable_exceptions: tuple[
            type[Exception], ...
        ] | None = None,
    ) -> None:

        self._start_times: dict[str, float] = {}
        self._lock = Lock()

        # Retry configuration.
        self._max_attempts = max(1, max_attempts)
        self._initial_retry_delay = max(
            0.0,
            initial_retry_delay,
        )
        self._max_retry_delay = max(
            0.0,
            max_retry_delay,
        )

        # Retry only known transient failures by default.
        self._retryable_exceptions = (
            retryable_exceptions
            if retryable_exceptions is not None
            else (
                TimeoutError,
                ConnectionError,
            )
        )

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(timezone.utc)

    def _start_timer(self, execution_id: str) -> None:
        with self._lock:
            self._start_times[execution_id] = time.perf_counter()

    def _stop_timer(self, execution_id: str) -> float | None:
        with self._lock:
            start_time = self._start_times.pop(
                execution_id,
                None,
            )

        if start_time is None:
            return None

        return round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

    # ---------------------------------------------------------
    # Retry configuration
    # ---------------------------------------------------------

    def _is_retryable(
        self,
        exception: Exception,
    ) -> bool:
        """
        Determine whether an exception is eligible for retry.
        """

        return isinstance(
            exception,
            self._retryable_exceptions,
        )

    def _get_retry_delay(
        self,
        attempt_count: int,
    ) -> float:
        """
        Calculate exponential backoff delay.

        Attempt 1 failure: 1 second
        Attempt 2 failure: 2 seconds
        Attempt 3 failure: 4 seconds
        """

        delay = (
            self._initial_retry_delay
            * (2 ** (attempt_count - 1))
        )

        return min(
            delay,
            self._max_retry_delay,
        )

    # ---------------------------------------------------------
    # Agent execution tracking
    # ---------------------------------------------------------

    def start_agent(
        self,
        agent_name: str,
    ) -> SpecializedAgentExecution:

        execution = SpecializedAgentExecution(
            agent_name=agent_name,
            status="running",
            started_at=self._utc_now(),
        )

        self._start_timer(execution.execution_id)

        logger.info(
            "Agent execution started: %s | execution_id=%s",
            agent_name,
            execution.execution_id,
        )

        return execution

    def complete_agent(
        self,
        execution: SpecializedAgentExecution,
        status: str = "success",
        summary: str | None = None,
        output: Any | None = None,
        error: str | None = None,
        tools_used: list[str] | None = None,
        tool_executions: list[ToolExecutionResponse] | None = None,
    ) -> SpecializedAgentExecution:

        execution.status = status
        execution.completed_at = self._utc_now()
        execution.duration_ms = self._stop_timer(
            execution.execution_id
        )

        if summary is not None:
            execution.summary = summary

        if output is not None:
            execution.output = output

        if error is not None:
            execution.error = error

        if tools_used is not None:
            execution.tools_used = tools_used

        if tool_executions is not None:
            execution.tool_executions = tool_executions

        logger.info(
            "Agent execution completed: %s | status=%s | duration=%s ms",
            execution.agent_name,
            execution.status,
            execution.duration_ms,
        )

        if execution.status == "failed":
            logger.error(
                "Agent execution failed: %s | error=%s",
                execution.agent_name,
                execution.error,
            )

        return execution

    # ---------------------------------------------------------
    # Tool execution tracking
    # ---------------------------------------------------------

    def start_tool(
        self,
        tool_name: str,
    ) -> ToolExecutionResponse:

        execution = ToolExecutionResponse(
            tool_name=tool_name,
            status="running",
            started_at=self._utc_now(),
            attempt_count=0,
            max_attempts=self._max_attempts,
            retryable=False,
        )

        self._start_timer(execution.execution_id)

        logger.info(
            "Tool execution started: %s | execution_id=%s",
            tool_name,
            execution.execution_id,
        )

        return execution

    def complete_tool(
        self,
        execution: ToolExecutionResponse,
        status: str = "success",
        output: Any | None = None,
        error: str | None = None,
    ) -> ToolExecutionResponse:

        execution.status = status
        execution.completed_at = self._utc_now()
        execution.duration_ms = self._stop_timer(
            execution.execution_id
        )

        if output is not None:
            execution.output = output

        if error is not None:
            execution.error = error

        logger.info(
            "Tool execution completed: %s | status=%s "
            "| attempts=%s/%s | duration=%s ms",
            execution.tool_name,
            execution.status,
            execution.attempt_count,
            execution.max_attempts,
            execution.duration_ms,
        )

        if execution.status == "failed":
            logger.error(
                "Tool execution failed: %s | error=%s",
                execution.tool_name,
                execution.error,
            )

        return execution

    # ---------------------------------------------------------
    # Execute tool with automatic retry and tracking
    # ---------------------------------------------------------

    async def execute_tool(
        self,
        tool_name: str,
        tool: Any,
        arguments: dict[str, Any],
        context: Any,
    ) -> tuple[
        ToolExecutionResponse,
        Any | None,
        str | None,
    ]:

        execution = self.start_tool(tool_name)

        last_error: str | None = None

        for attempt in range(
            1,
            self._max_attempts + 1,
        ):

            execution.attempt_count = attempt

            logger.info(
                "Executing tool: %s | attempt=%s/%s",
                tool_name,
                attempt,
                self._max_attempts,
            )

            try:
                output = await tool.execute(
                    arguments=arguments,
                    context=context,
                )

                execution.retryable = False

                self.complete_tool(
                    execution=execution,
                    status="success",
                    output=output,
                )

                logger.info(
                    "Tool execution succeeded: %s | attempt=%s",
                    tool_name,
                    attempt,
                )

                return execution, output, None

            except Exception as exception:

                last_error = str(exception)

                retryable = self._is_retryable(
                    exception
                )

                execution.retryable = retryable

                logger.warning(
                    "Tool execution attempt failed: %s "
                    "| attempt=%s/%s | retryable=%s | error=%s",
                    tool_name,
                    attempt,
                    self._max_attempts,
                    retryable,
                    last_error,
                )

                # Stop immediately for permanent failures.
                if not retryable:
                    break

                # Stop when the maximum attempt count is reached.
                if attempt >= self._max_attempts:
                    break

                delay = self._get_retry_delay(attempt)

                logger.info(
                    "Retrying tool: %s | next_attempt=%s "
                    "| retry_delay=%s seconds",
                    tool_name,
                    attempt + 1,
                    delay,
                )

                if delay > 0:
                    await asyncio.sleep(delay)

        # All permitted attempts failed.
        self.complete_tool(
            execution=execution,
            status="failed",
            error=last_error or "Tool execution failed.",
        )

        logger.error(
            "Tool execution exhausted: %s | attempts=%s/%s",
            tool_name,
            execution.attempt_count,
            execution.max_attempts,
        )

        return execution, None, execution.error
