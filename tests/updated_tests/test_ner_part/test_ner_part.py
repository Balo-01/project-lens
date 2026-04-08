from ner_part import mask_entities

class StubNLP:
    def __call__(self, text, aggregation_strategy="max"):
        return [
            {"word": "John Smith", "entity_group": "PER"},
            {"word": "New York", "entity_group": "LOC"},
        ]

def test_mask_entities_masks_and_returns_entities():
    text = "John Smith went to New York"
    result = mask_entities(text, StubNLP())

    assert "masked_text" in result
    assert "entities" in result
    assert result["masked_text"] == "[PER] went to [LOC]"
    assert result["entities"] == [
        {"text": "John Smith", "type": "PER"},
        {"text": "New York", "type": "LOC"},
    ]
