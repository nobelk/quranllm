import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.text.chroma_embedding_store import ChromaDBEmbeddingStore
from src.text.embedding_util import generate_embedding


class TestChromaDBEmbeddingStore:
    """Test suite for ChromaDBEmbeddingStore implementation."""

    @pytest.fixture
    def mock_openai_client(self):
        """Create a mock OpenAI client."""
        client = MagicMock()
        # Mock the embeddings.create response
        mock_response = MagicMock()
        mock_response.data = [MagicMock()]
        mock_response.data[0].embedding = [0.1] * 1536  # Standard embedding dimension
        client.embeddings.create = AsyncMock(return_value=mock_response)
        return client

    @pytest.fixture
    def embedding_store(self, mock_openai_client):
        """Create a ChromaDBEmbeddingStore instance."""
        return ChromaDBEmbeddingStore(
            openai_client=mock_openai_client,
            embedding_model="text-embedding-ada-002"
        )

    @pytest.mark.asyncio
    async def test_generate_embedding(self, mock_openai_client):
        """Test that generate_embedding calls OpenAI API correctly."""
        text = "Test text for embedding"

        embedding = await generate_embedding(
            mock_openai_client,
            "text-embedding-ada-002",
            text
        )

        # Verify the embedding is returned
        assert embedding == [0.1] * 1536
        # Verify the API was called with correct parameters
        mock_openai_client.embeddings.create.assert_called_once_with(
            model="text-embedding-ada-002",
            input=text,
            encoding_format="float"
        )

    @pytest.mark.asyncio
    async def test_store_index(self, embedding_store, mock_openai_client):
        """Test storing a document in ChromaDB."""
        doc_id = "001_1_3"
        output_text = "In the name of Allah, the Most Gracious, the Most Merciful."
        metadata = {
            "chapter": "001",
            "surah": "Al-Fatihah",
            "verse": "1-3"
        }

        result = await embedding_store.store_index(
            openai_client=mock_openai_client,
            db_client=None,  # ChromaDB uses internal client
            index_name="quran_test",
            embedding_model="text-embedding-ada-002",
            doc_id=doc_id,
            output_text=output_text,
            metadata=metadata
        )

        # Verify success
        assert result == 1

        # Verify the collection was created
        assert "quran_test" in embedding_store._collections

    @pytest.mark.asyncio
    async def test_query_index(self, embedding_store, mock_openai_client):
        """Test querying the ChromaDB collection."""
        # First, store a document
        doc_id = "001_1_3"
        output_text = "In the name of Allah, the Most Gracious, the Most Merciful."
        metadata = {
            "chapter": "001",
            "surah": "Al-Fatihah",
            "verse": "1-3"
        }

        await embedding_store.store_index(
            openai_client=mock_openai_client,
            db_client=None,
            index_name="quran_test",
            embedding_model="text-embedding-ada-002",
            doc_id=doc_id,
            output_text=output_text,
            metadata=metadata
        )

        # Now query for it
        query_text = "mercy of Allah"
        results = await embedding_store.query_index(
            openai_client=mock_openai_client,
            db_client=None,
            index_name="quran_test",
            embedding_model="text-embedding-ada-002",
            query_text=query_text,
            top_k=5
        )

        # Verify results
        assert len(results) == 1
        assert results[0]["id"] == doc_id
        assert "score" in results[0]
        assert "metadata" in results[0]
        assert results[0]["metadata"]["text"] == output_text

    @pytest.mark.asyncio
    async def test_store_multiple_documents(self, embedding_store, mock_openai_client):
        """Test storing multiple documents."""
        documents = [
            ("001_1_3", "First verse", {"chapter": "001", "verse": "1-3"}),
            ("001_4_6", "Second verse", {"chapter": "001", "verse": "4-6"}),
            ("002_1_3", "Third verse", {"chapter": "002", "verse": "1-3"}),
        ]

        for doc_id, text, metadata in documents:
            result = await embedding_store.store_index(
                openai_client=mock_openai_client,
                db_client=None,
                index_name="quran_multi_test",
                embedding_model="text-embedding-ada-002",
                doc_id=doc_id,
                output_text=text,
                metadata=metadata
            )
            assert result == 1

        # Query and verify all documents are stored
        results = await embedding_store.query_index(
            openai_client=mock_openai_client,
            db_client=None,
            index_name="quran_multi_test",
            embedding_model="text-embedding-ada-002",
            query_text="verse",
            top_k=3
        )

        assert len(results) == 3

    @pytest.mark.asyncio
    async def test_embedding_generation_error(self, mock_openai_client):
        """Test error handling when embedding generation fails."""
        # Make the API call raise an exception
        mock_openai_client.embeddings.create = AsyncMock(
            side_effect=Exception("API Error")
        )

        with pytest.raises(Exception, match="API Error"):
            await generate_embedding(
                mock_openai_client,
                "text-embedding-ada-002",
                "test text"
            )

    @pytest.mark.asyncio
    async def test_process_documents_not_implemented(self, embedding_store):
        """Test that process_documents raises NotImplementedError."""
        with pytest.raises(NotImplementedError):
            await embedding_store.process_documents()

    @pytest.mark.asyncio
    async def test_collection_caching(self, embedding_store, mock_openai_client):
        """Test that collections are cached properly."""
        # Store two documents in the same collection
        await embedding_store.store_index(
            openai_client=mock_openai_client,
            db_client=None,
            index_name="quran_cache_test",
            embedding_model="text-embedding-ada-002",
            doc_id="001_1_3",
            output_text="First text",
            metadata={"chapter": "001"}
        )

        # Get the collection from cache
        first_collection = embedding_store._collections["quran_cache_test"]

        # Store another document
        await embedding_store.store_index(
            openai_client=mock_openai_client,
            db_client=None,
            index_name="quran_cache_test",
            embedding_model="text-embedding-ada-002",
            doc_id="001_4_6",
            output_text="Second text",
            metadata={"chapter": "001"}
        )

        # Verify the same collection object is used
        second_collection = embedding_store._collections["quran_cache_test"]
        assert first_collection is second_collection
