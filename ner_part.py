# import necessary libraries for Named Entity Recognition (NER)

from transformers import AutoTokenizer, AutoModelForTokenClassification
from transformers import pipeline

tokenizer = None
model = None

nlp = None


def get_nlp():
    global tokenizer, model, nlp

    if nlp is None:
        tokenizer = AutoTokenizer.from_pretrained("dslim/distilbert-NER")
        model = AutoModelForTokenClassification.from_pretrained("dslim/distilbert-NER")
        nlp = pipeline("ner", model=model, tokenizer=tokenizer)

    return nlp


# function to masked entities 

def mask_entities(text: str, nlp) -> dict:
    """Mask named entities in the input text with their entity types.

    Args:
        text (str): The input text to process.
        nlp (pipeline): The NLP pipeline for named entity recognition.

    Returns:
        dict: A dictionary containing the masked text and a list of entities with their details.
    """
    predictions = nlp(text, aggregation_strategy="max")


    masked_text = text
    for pred in predictions:
        word = pred['word']
        entity_type = f"[{pred['entity_group']}]"
        masked_text = masked_text.replace(word, entity_type)


    entities = []
    for pred in predictions:
        entities.append({
            "text": pred['word'],
            "type": pred['entity_group']
        })

    return {
        "masked_text": masked_text,
        "entities": entities
    }


# test part 
# OBSOLETE
# text = "John Smith went to New York"
# result = mask_entities(text, nlp)
# result
