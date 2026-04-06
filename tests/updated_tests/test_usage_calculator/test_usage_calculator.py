from utils.usage.usage_calculator import DEFAULT_TOTALS_TEMPLATE
from utils.usage.usage_calculator import UsageCalculator


def test_count_tokens_input_empty(calculator: UsageCalculator):
    assert calculator.count_tokens_input([]) == 0


def test_count_tokens_input_basic(
    monkeypatch,
    calculator: UsageCalculator,
    fake_encoding,
    message,
):
    monkeypatch.setattr(
        "utils.usage.usage_calculator.tiktoken.encoding_for_model",
        lambda _model: fake_encoding,
    )

    tokens = calculator.count_tokens_input(message)

    expected_result = (
        calculator.cfg.TOKENS_PER_MESSAGE
        + calculator.cfg.TOKENS_PER_NAME
        + 2
        + calculator.cfg.REPLY_LEADING
    )

    assert isinstance(tokens, int)
    assert tokens == expected_result


def test_count_tokens_output_empty(calculator: UsageCalculator):
    assert calculator.count_tokens_output("") == 0


def test_count_tokens_output_uses_cl100k_base_when_model_not_found(
    monkeypatch,
    calculator: UsageCalculator,
    fake_encoding,
    usage_dummy_logger,
):
    calculator.logger_error = usage_dummy_logger

    def fake_encoding_for_model(_model):
        raise KeyError("model not found")

    def fake_get_encoding(name):
        assert name == "cl100k_base"
        return fake_encoding

    monkeypatch.setattr(
        "utils.usage.usage_calculator.tiktoken.encoding_for_model",
        fake_encoding_for_model,
    )
    monkeypatch.setattr(
        "utils.usage.usage_calculator.tiktoken.get_encoding",
        fake_get_encoding,
    )

    text = "Hello fallback test"
    tokens = calculator.count_tokens_output(text)

    assert isinstance(tokens, int)
    assert tokens == 3
    assert len(usage_dummy_logger.calls) == 1
    assert usage_dummy_logger.calls[0] == (
        "Model '%s' not found in tiktoken, falling back to cl100k_base.",
        (calculator.cfg.MODEL,),
    )


def test_count_tokens_input_uses_cl100k_base_when_model_not_found(
    monkeypatch,
    calculator: UsageCalculator,
    fake_encoding,
    message,
    usage_dummy_logger,
):
    calculator.logger_error = usage_dummy_logger

    def fake_encoding_for_model(_model):
        raise KeyError("model not found")

    def fake_get_encoding(name):
        assert name == "cl100k_base"
        return fake_encoding

    monkeypatch.setattr(
        "utils.usage.usage_calculator.tiktoken.encoding_for_model",
        fake_encoding_for_model,
    )
    monkeypatch.setattr(
        "utils.usage.usage_calculator.tiktoken.get_encoding",
        fake_get_encoding,
    )

    tokens = calculator.count_tokens_input(message)

    expected_result = (
        calculator.cfg.TOKENS_PER_MESSAGE
        + calculator.cfg.TOKENS_PER_NAME
        + 2
        + calculator.cfg.REPLY_LEADING
    )

    assert isinstance(tokens, int)
    assert tokens == expected_result
    assert len(usage_dummy_logger.calls) == 1
    assert usage_dummy_logger.calls[0] == (
        "Model '%s' not found in tiktoken, falling back to cl100k_base.",
        (calculator.cfg.MODEL,),
    )


def test_count_tokens_output_basic(
    monkeypatch,
    calculator: UsageCalculator,
    fake_encoding,
):
    monkeypatch.setattr(
        "utils.usage.usage_calculator.tiktoken.encoding_for_model",
        lambda _model: fake_encoding,
    )

    text = "Hello, how are you?"
    tokens = calculator.count_tokens_output(text)

    assert isinstance(tokens, int)
    assert tokens == 4


def test_cost_per_input(calculator: UsageCalculator):
    assert calculator.cost_per_input(0) == 0.0
    assert calculator.cost_per_input(None) == 0.0
    assert calculator.cost_per_input(-100) == 0.0
    assert calculator.cost_per_input(1000) == calculator.cfg.INPUT_USD_PER_1K


def test_cost_per_output(calculator: UsageCalculator):
    assert calculator.cost_per_output(0) == 0.0
    assert calculator.cost_per_output(None) == 0.0
    assert calculator.cost_per_output(-100) == 0.0
    assert calculator.cost_per_output(1000) == calculator.cfg.OUTPUT_USD_PER_1K


def test_cost_per_interaction(
    monkeypatch,
    calculator: UsageCalculator,
    message,
):
    monkeypatch.setattr(calculator, "count_tokens_input", lambda _: 10)
    monkeypatch.setattr(calculator, "count_tokens_output", lambda _: 5)

    result = calculator.cost_per_interaction(message, "Hello")

    assert "prompt_tokens" in result
    assert "completion_tokens" in result
    assert "total_cost_usd" in result
    assert result["prompt_tokens"] == 10
    assert result["completion_tokens"] == 5
    assert result["total_tokens"] == 15
    assert result["input_cost_usd"] == calculator.cost_per_input(10)
    assert result["output_cost_usd"] == calculator.cost_per_output(5)


def test_cost_per_interaction_error(calculator: UsageCalculator):
    result = calculator.cost_per_interaction("hello world", "completion")
    assert result == dict(DEFAULT_TOTALS_TEMPLATE)