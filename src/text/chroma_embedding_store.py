import logging
from typing import Any, Dict, List

import chromadb

from src.text.text_embedding_store import TextEmbeddingStoreBase
from src.text.embedding_util import generate_embedding

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class ChromaDBEmbeddingStore(TextEmbeddingStoreBase):
    """
    In-memory ChromaDB implementation of TextEmbeddingStoreBase.

    This implementation uses ChromaDB's in-memory client for storing and querying
    document embeddings. It's suitable for development, testing, or applications
    that don't require persistent storage.
    """

    def __init__(self, openai_client: Any, embedding_model: str = "text-embedding-ada-002"):
        """
        Initialize the ChromaDB embedding store.

        Args:
            openai_client: OpenAI client for generating embeddings
            embedding_model: OpenAI embedding model to use (default: text-embedding-ada-002)
        """
        self.openai_client = openai_client
        self.embedding_model = embedding_model
        # Create persistent ChromaDB client
        self.db_client = chromadb.PersistentClient(path="./chroma_data")
        self._collections = {}  # Cache for collections

    def _get_or_create_collection(self, collection_name: str):
        """
        Get or create a ChromaDB collection.

        Args:
            collection_name: Name of the collection

        Returns:
            ChromaDB collection object
        """
        if collection_name not in self._collections:
            try:
                self._collections[collection_name] = self.db_client.get_or_create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": "cosine"}  # Use cosine similarity like Pinecone
                )
            except Exception as e:
                logging.error(f"Error creating collection {collection_name}: {str(e)}")
                raise
        return self._collections[collection_name]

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
        """
        Store a document embedding in ChromaDB.

        Args:
            openai_client: OpenAI client for generating embeddings
            db_client: ChromaDB client (not used - uses internal client)
            index_name: Name of the collection to store in
            embedding_model: OpenAI embedding model to use
            doc_id: Unique document identifier
            output_text: The text content to embed and store
            metadata: Dictionary of metadata to store with the document

        Returns:
            1 on success, 0 on failure
        """
        try:
            # Generate embedding
            embedding = await generate_embedding(
                openai_client, embedding_model, output_text
            )

            # Prepare metadata
            if metadata is None:
                metadata = {}
            metadata["text"] = output_text  # Store original text in metadata

            # Get or create collection
            collection = self._get_or_create_collection(index_name)

            # Add document to collection
            collection.add(
                ids=[doc_id],
                embeddings=[embedding],
                metadatas=[metadata]
            )

            logging.debug(f"Stored embedding for doc_id: {doc_id}")
            return 1
        except Exception as e:
            logging.error(f"Error storing index for doc_id {doc_id}: {str(e)}")
            return 0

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
        Query the ChromaDB collection with a text query.

        Args:
            openai_client: OpenAI client for generating embeddings
            db_client: ChromaDB client (not used - uses internal client)
            index_name: Name of the collection to query
            embedding_model: OpenAI embedding model to use
            query_text: The search query text
            top_k: Number of top results to return (default: 5)

        Returns:
            List of dictionaries containing match results with scores and metadata

        Raises:
            Exception: If query fails
        """
        try:
            # Generate embedding for the query
            query_embedding = await generate_embedding(
                openai_client, embedding_model, query_text
            )

            # Get the collection
            collection = self._get_or_create_collection(index_name)

            # Query the collection
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["metadatas", "distances"]
            )

            # Print and return results
            logging.info(f"\nQuery: {query_text}")
            logging.info(f"Found {len(results['ids'][0])} results:\n")

            matches = []
            for i in range(len(results['ids'][0])):
                doc_id = results['ids'][0][i]
                distance = results['distances'][0][i]
                # Convert distance to similarity score (ChromaDB uses distance, Pinecone uses similarity)
                # For cosine distance: similarity = 1 - distance
                score = 1 - distance
                metadata = results['metadatas'][0][i]

                logging.info(f"Result {i+1}:")
                logging.info(f"  Score: {score:.4f}")
                logging.info(f"  ID: {doc_id}")
                logging.info(f"  Metadata: {metadata}")
                if "text" in metadata:
                    logging.info(f"  Text: {metadata['text'][:200]}...")
                logging.info("")

                matches.append({
                    "id": doc_id,
                    "score": score,
                    "metadata": metadata,
                })

            return matches

        except Exception as e:
            logging.error(f"Error querying index: {str(e)}")
            raise
