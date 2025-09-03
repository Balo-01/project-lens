from __future__ import annotations
from datetime import datetime, timezone


from utils.usage.usage_calculator import UsageCalculator
from config.config import ModelConfig
from utils.usage.usage_models import DEFAULT_TOTALS_TEMPLATE


class UsageTracker:
    """
    Tracks and aggregates usage events and costs in memory,
    organized by user and session.
    Provides methods to add usage, retrieve session/user interactions,
    and compute running totals for reporting or billing.
    """

    def __init__(self, cfg: type[ModelConfig] = ModelConfig) -> None:
        """
        Initialize UsageTracker with a UsageCalculator instance.

        Args:
            cfg (type[ModelConfig], optional): The configuration class containing
                model name, pricing, and token overhead values. Defaults to ModelConfig.

        Sets:
            self.calculator: UsageCalculator instance for cost calculations.
            self._compute: Reference to the cost calculation function.
            self._store: Dictionary mapping (user_id, session_id) to usage events.
            self._totals_session: Dictionary mapping (user_id, session_id) to session totals.
            self._totals_user: Dictionary mapping user_id to user totals.
        """
        self.calculator = UsageCalculator(cfg)

        self._compute = self.calculator.cost_per_interaction

        # (user_id, session_id) -> list of usage events
        self._store: dict[tuple[str, str], list[dict]] = {}
        # (user_id, session_id) -> session totals
        self._totals_session: dict[tuple[str, str], dict] = {}
        # user_id -> user totals across all sessions
        self._totals_user: dict[str, dict] = {}

    def _now(self) -> str:
        """
        Return current UTC time as ISO 8601 string.

        Returns:
            str: Current UTC timestamp in ISO 8601 format.
        """
        return datetime.now(timezone.utc).isoformat()

    def add_usage(
        self,
        user_id: str,
        session_id: str,
        messages: list[dict],
        completion_text: str,
        prompt_message_id: str | None = None,
        completion_message_id: str | None = None,
    ) -> dict:
        """
        Adds a usage event for a user/session, computes tokens and costs,
        stores the interaction, and updates running totals.

        Args:
            user_id (str): Unique identifier for the user.
            session_id (str): Unique identifier for the session.
            messages (list[dict]): List of prompt messages.
            completion_text (str): The completion text from the model.
            prompt_message_id (str, optional): ID of the prompt message.
            completion_message_id (str, optional): ID of the completion message.

        Returns:
            dict: Dictionary containing the last interaction, session totals, and user totals.
        """

        # Compute per-interaction metrics (tokens and costs)
        stats = self._compute(messages, completion_text)

        # Build the usage event (no raw texts stored)
        usage_event = {
            "user_id": user_id,
            "session_id": session_id,
            "timestamp": self._now(),
            "prompt_message_id": prompt_message_id,
            "completion_message_id": completion_message_id,
            "prompt_tokens": stats["prompt_tokens"],
            "completion_tokens": stats["completion_tokens"],
            "total_tokens": stats["total_tokens"],
            "input_cost_usd": stats["input_cost_usd"],
            "output_cost_usd": stats["output_cost_usd"],
            "total_cost_usd": stats["total_cost_usd"],
        }

        # Store the interaction under (user_id, session_id)
        key = (user_id, session_id)
        if key not in self._store:
            self._store[key] = []
        self._store[key].append(usage_event)

        # Update per-session running totals
        if key not in self._totals_session:
            self._totals_session[key] = dict(DEFAULT_TOTALS_TEMPLATE)
        session_totals = self._totals_session[key]
        session_totals["interactions"] += 1
        session_totals["prompt_tokens"] += usage_event["prompt_tokens"]
        session_totals["completion_tokens"] += usage_event["completion_tokens"]
        session_totals["total_tokens"] += usage_event["total_tokens"]
        session_totals["input_cost_usd"] += usage_event["input_cost_usd"]
        session_totals["output_cost_usd"] += usage_event["output_cost_usd"]
        session_totals["total_cost_usd"] += usage_event["total_cost_usd"]

        # Update per-user running totals (across all sessions)
        if user_id not in self._totals_user:
            self._totals_user[user_id] = dict(DEFAULT_TOTALS_TEMPLATE)
        user_totals = self._totals_user[user_id]
        user_totals["interactions"] += 1
        user_totals["prompt_tokens"] += usage_event["prompt_tokens"]
        user_totals["completion_tokens"] += usage_event["completion_tokens"]
        user_totals["total_tokens"] += usage_event["total_tokens"]
        user_totals["input_cost_usd"] += usage_event["input_cost_usd"]
        user_totals["output_cost_usd"] += usage_event["output_cost_usd"]
        user_totals["total_cost_usd"] += usage_event["total_cost_usd"]

        # Return the interaction and updated totals
        return {
            "last_interaction": usage_event,
            "session_totals": session_totals,
            "user_totals": user_totals,
        }

    def get_session_interactions(
        self, user_id: str, session_id: str
    ) -> list[dict]:
        """
        Return all stored interactions for a (user_id, session_id).

        Args:
            user_id (str): Unique identifier for the user.
            session_id (str): Unique identifier for the session.

        Returns:
            list[dict]: List of usage events for the session.
        """
        return list(self._store.get((user_id, session_id), []))

    def get_session_totals(self, user_id: str, session_id: str) -> dict:
        """
        Return current aggregated totals for a (user_id, session_id).

        Args:
            user_id (str): Unique identifier for the user.
            session_id (str): Unique identifier for the session.

        Returns:
            dict: Aggregated totals for the session.
        """
        return dict(
            self._totals_session.get(
                (user_id, session_id),
                DEFAULT_TOTALS_TEMPLATE,
            ),
        )

    def get_user_totals(self, user_id: str) -> dict:
        """
        Return aggregated totals for a user across all sessions.

        Args:
            user_id (str): Unique identifier for the user.

        Returns:
            dict: Aggregated totals for the user.
        """
        return dict(
            self._totals_user.get(
                user_id,
                DEFAULT_TOTALS_TEMPLATE,
            ),
        )