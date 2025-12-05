import abc
import logging
from typing import Any, Dict, List

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class TextEmbeddingStoreBase(abc.ABC):
    async def query_index(
            self,
            openai_client: Any,
            db_client: Any,
            index_name: str,
            embedding_model: str,
            query_text: str,
            top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Query the Pinecone vector database with a text query.

        Args:
            openai_client: OpenAI client for generating embeddings
            db_client: Pinecone client
            index_name: Name of the Pinecone index to query
            embedding_model: OpenAI embedding model to use
            query_text: The search query text
            top_k: Number of top results to return (default: 5)

        Returns:
            List of dictionaries containing match results with scores and metadata
        """
        try:
            # Generate embedding for the query
            query_embedding = await generate_embedding(
                openai_client, embedding_model, query_text
            )

            # Get the index and query it
            index = db_client.Index(index_name)
            results = index.query(
                vector=query_embedding, top_k=top_k, include_metadata=True
            )

            # Print and return results
            logging.info(f"\nQuery: {query_text}")
            logging.info(f"Found {len(results.matches)} results:\n")

            matches = []
            for i, match in enumerate(results.matches, 1):
                logging.info(f"Result {i}:")
                logging.info(f"  Score: {match.score}")
                logging.info(f"  ID: {match.id}")
                logging.info(f"  Metadata: {match.metadata}")
                if "text" in match.metadata:
                    logging.info(f"  Text: {match.metadata['text'][:200]}...")
                logging.info("")

                matches.append(
                    {
                        "id": match.id,
                        "score": match.score,
                        "metadata": match.metadata,
                    }
                )

            return matches

        except Exception as e:
            logging.error(f"Error querying index: {str(e)}")
            raise

    @abc.abstractmethod
    async def store_index(
            self,
            openai_client: Any,
            db_client,
            index_name: str,
            embedding_model: str,
            doc_id: str,
            output_text: str,
            metadata: Dict[str, str],
    ):
        pass

    @abc.abstractmethod
    async def query_index(
            self,
            openai_client: Any,
            db_client: Any,
            index_name: str,
            embedding_model: str,
            query_text: str,
            top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        pass