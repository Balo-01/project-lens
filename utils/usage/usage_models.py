from typing import TypedDict, Optional


class UsageEvent(TypedDict):
    """
    Represents a single usage event for tracking OpenAI API interactions.

    Captures user and session identifiers, timestamps, optional message IDs,
    and detailed usage metrics including token counts and cost breakdowns.

    Attributes:
        user_id (str): Unique identifier for the user.
        session_id (str): Unique identifier for the session.
        timestamp (str): ISO-formatted timestamp of the event.
        prompt_message_id (Optional[str]): ID of the prompt message (if available).
        completion_message_id (Optional[str]): ID of the completion message (if available).
        prompt_tokens (int): Number of tokens in the prompt.
        completion_tokens (int): Number of tokens in the completion.
        total_tokens (int): Total tokens used in the interaction.
        input_cost_usd (float): Cost in USD for input tokens.
        output_cost_usd (float): Cost in USD for output tokens.
        total_cost_usd (float): Total cost in USD for the interaction.
    """
    user_id: str
    session_id: str
    timestamp: str

    # Optional message IDs for linking to related messages in the database
    prompt_message_id: Optional[str]
    completion_message_id: Optional[str]

    # Usage metrics (token counts and cost breakdowns)
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    input_cost_usd: float
    output_cost_usd: float
    total_cost_usd: float


class Totals(TypedDict):
    """
    Aggregated counters for usage statistics.

    Used for both per-session and per-user totals, summarizing the number of interactions,
    token usage, and cost breakdowns.

    Attributes:
        interactions (int): Number of interactions.
        prompt_tokens (int): Total prompt tokens.
        completion_tokens (int): Total completion tokens.
        total_tokens (int): Total tokens used.
        input_cost_usd (float): Total cost for input tokens.
        output_cost_usd (float): Total cost for output tokens.
        total_cost_usd (float): Total cost for all interactions.
    """
    interactions: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    input_cost_usd: float
    output_cost_usd: float
    total_cost_usd: float


# A reusable template for initializing totals
DEFAULT_TOTALS_TEMPLATE: Totals = {
    "interactions": 0,
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "total_tokens": 0,
    "input_cost_usd": 0.0,
    "output_cost_usd": 0.0,
    "total_cost_usd": 0.0,
}
