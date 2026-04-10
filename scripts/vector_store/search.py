from scripts.vector_store.document_repository import DocumentsRepository
import re
import numpy as np
import logging
from config.config import ModelConfig, NERConfig, LoggerConfig
from transformers import AutoTokenizer, AutoModelForTokenClassification
from transformers import pipeline
from utils.logging_setup import get_loggers

import streamlit as st
import openai


class DocumentSearcher:
    """
    Provides methods for searching documents using exact match and
    semantic similarity.
    """

    def __init__(self, repository: DocumentsRepository):
        """
        Args:
            repository (DocumentsRepository):
            The repository instance for document access.

        Initializes the DocumentSearcher with a document repository and an
        error logger.
        """
        self.repository = repository
        self.logger_error = logging.getLogger(LoggerConfig.LOG_NAME_ERROR)

    def search_exact(self, query: str, max_results: int) -> list:
        """
        Args:
            query (str): The search string to look for in document content.
            max_results (int): The maximum number of results to return.

        Returns:
            list: List of matching chunks with metadata and highlighted
            content.

        Searches for exact (case-insensitive) matches of the query string
        in the content of all documents.
        Returns up to max_results chunks, sorted by the number of matches,
        with the query highlighted in the content.
        Logs any errors encountered during execution.
        """
        try:
            all_chunks = self.repository.list_documents()
            logger_info, logger_error = get_loggers(LoggerConfig())
            logger_info.info(
                f"[search.py] Total chunks in repository: {len(all_chunks)}"
            )

            matches = []
            for chunk in all_chunks:
                chunk_text = chunk.content
                logger_info.info(
                    f"[search.py] Searching in chunk ID {chunk.id} from document {chunk.document_name}, chunk text: {chunk.content}"
                )
                count = len(
                    re.findall(re.escape(query), chunk_text, flags=re.IGNORECASE)
                )

                logger_info.info(f"[search.py] Found {count} matches")
                if count > 0:
                    matches.append(
                        {
                            "chunk_id": chunk.id,
                            "document_source": chunk.document_name,
                            "chunk_metadata": {"page": chunk.meta.get("page")},
                            "content": chunk_text,
                            "count": count,
                        }
                    )
            matches.sort(key=lambda x: x["count"], reverse=True)
            top_matches = matches[:max_results]
            for match in top_matches:
                match["content"] = re.sub(
                    re.escape(query),
                    f"<mark>{query}</mark>",
                    match["content"],
                    flags=re.IGNORECASE,
                )
            logger_info.info(f"[search.py] Returning {len(top_matches)} top matches")
            return top_matches
        except re.error as e:
            self.logger_error.error(f"search_exact regex error: {e}")
            return []
        except (KeyError, AttributeError) as e:
            self.logger_error.error(f"search_exact data shape error: {e}")
            return []
        except (TypeError, ValueError) as e:
            self.logger_error.error(f"search_exact type/value error: {e}")
            return []

    def search_cosine(self, query: str, top_k: int) -> list:
        """
        Args:
            query (str): The search string to embed and compare semantically.
            top_k (int): The maximum number of top results to return based on
            cosine similarity.

        Returns:
            list: List of chunks sorted by cosine similarity score.

        Calculates the cosine similarity between the query embedding and each
        document chunk embedding.
        Returns up to top_k most similar chunks, sorted by similarity
        (closest to 1).
        Logs any errors encountered during execution.
        """
        try:
            response = self.repository._client.embeddings.create(
                input=query, model=ModelConfig.EMBEDDING_MODEL
            )
            query_embedding = np.array(response.data[0].embedding)

            all_chunks = self.repository.list_documents()
            results = []
            for chunk in all_chunks:
                chunk_embedding = np.array(chunk.embedding)
                if chunk_embedding is not None and len(chunk_embedding) == len(
                    query_embedding
                ):
                    cosine_sim = np.dot(query_embedding, chunk_embedding) / (
                        np.linalg.norm(query_embedding)
                        * np.linalg.norm(chunk_embedding)
                    )
                else:
                    cosine_sim = None
                results.append(
                    {
                        "chunk_id": chunk.id,
                        "document_source": chunk.document_name,
                        "chunk_metadata": {"page": chunk.meta.get("page")},
                        "content": chunk.content,
                        "cosine_score": cosine_sim,
                    }
                )

            results = [r for r in results if r["cosine_score"] is not None]
            results.sort(key=lambda x: x["cosine_score"], reverse=True)
            return results[:top_k]
        except (openai.RateLimitError, openai.APIConnectionError) as e:
            self.logger_error.error(
                f"search_cosine transient OpenAI error: {e}"
            )
            return []
        except openai.BadRequestError as e:
            self.logger_error.error(f"search_cosine OpenAI bad request error: {e}")
            return []
        except openai.APIError as e:
            self.logger_error.error(f"search_cosine OpenAI API error: {e}")
            return []
        except np.linalg.LinAlgError as e:
            self.logger_error.error(f"search_cosine linear algebra error: {e}")
            return []
        except (IndexError, KeyError, AttributeError) as e:
            self.logger_error.error(f"search_cosine data shape error: {e}")
            return []
        except (TypeError, ValueError) as e:
            self.logger_error.error(f"search_cosine type/value error: {e}")
            return []


class EntityProcessor:
    """
    Processes and extracts entities from text using a language model.
    """

    def __init__(self) -> None:
        self.nlp = self.__create_nlp_pipeline()

    def __create_nlp_pipeline(self) -> pipeline:
        """
        Creates and returns an NLP pipeline for named entity recognition.

        Returns:
            pipeline: An NLP pipeline for named entity recognition.
        """
        model_name = NERConfig.MODEL_NAME
        model_cache_dir = NERConfig.CACHE_DIR
        tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=model_cache_dir)
        model = AutoModelForTokenClassification.from_pretrained(
            model_name, cache_dir=model_cache_dir
        )
        nlp = pipeline("ner", model=model, tokenizer=tokenizer)
        return nlp

    def __mask_entities(self, predictions: list, text: str) -> str:
        """
        Mask named entities in the input text with their entity types.
        Args:
            predictions (list): The list of entity predictions from the NLP pipeline.
            text (str): The input text to process.
        Returns:
            str: The masked text with entities replaced by their types.
        """
        for pred in predictions:
            word = pred["word"]
            entity_type = f"[{pred['entity_group']}]"
            text = text.replace(word, entity_type)
        return text

    def __retrieve_entities(self, predictions: list) -> list:
        """
        Extracts entities from the NLP pipeline predictions.

        Args:
            predictions (list): The list of entity predictions from the NLP pipeline.
        Returns:
            list: A list of entities with their text and type.
        """
        entities = []
        for pred in predictions:
            entities.append({"text": pred["word"], "type": pred["entity_group"]})
        return entities

    def __save_entities(self, entities: list) -> None:
        """
        Saves entities to the session state.

        Args:
            entities (list): A list of dicts of 'text' and 'type' of entities.
        """
        if "entities" not in st.session_state:
            st.session_state.entities = []
        st.session_state.entities = [e["text"] for e in entities]
        return

    def retrieve_and_mask_entities(self, text: str, save_entities: bool = True) -> dict:
        """
        Mask named entities in the input text with their entity types.

        Args:
            text (str): The input text to process.
            nlp (pipeline): The NLP pipeline for named entity recognition.
            save_entities (bool): Whether to save the extracted entities to session state. Default is True.
        Returns:
            dict: A dictionary containing the masked text and a list of entities with their details.
        """

        predictions = self.nlp(text, aggregation_strategy="max")

        masked_text = self.__mask_entities(predictions, text)
        entities = self.__retrieve_entities(predictions)
        if save_entities:
            self.__save_entities(entities)

        return {"masked_text": masked_text, "entities": entities}

    # Example usage:

    def empty_entities(self) -> None:
        if "entities" in st.session_state:
            st.session_state.entities = []


# text = "John Smith went to New York"
# processor = EntityProcessor()
# result = processor.retrieve_and_mask_entities(text)
