import logging
from typing import Any, List

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


async def generate_embedding(
    openai_client: Any,
    embedding_model: str,
    text: str
) -> List[float]:
    """
    Generate embedding for a single text using OpenAI API.

    Args:
        openai_client: OpenAI client instance
        embedding_model: OpenAI embedding model to use
        text: The text to embed

    Returns:
        List of floats representing the embedding vector

    Raises:
        Exception: If embedding generation fails
    """
    try:
        response = await openai_client.embeddings.create(
            model=embedding_model,
            input=text,
            encoding_format="float"
        )
        return response.data[0].embedding
    except Exception as e:
        logging.error(f"Error generating embedding: {e}")
        raise
