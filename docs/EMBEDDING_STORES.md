# Embedding Stores Documentation

This document describes the text embedding store implementations available in the QuranLLM project.

## Overview

The project uses a base abstract class `TextEmbeddingStoreBase` that defines the interface for storing and querying text embeddings. Multiple implementations are available for different vector databases.

## Architecture

### Base Class: `TextEmbeddingStoreBase`

Located in: `src/text/text_embedding_store.py`

This abstract base class defines four core methods that all implementations must provide:

1. **`process_documents()`** - Process and index documents from a directory
2. **`generate_embedding(openai_client, embedding_model, text)`** - Generate embeddings using OpenAI
3. **`store_index(openai_client, db_client, index_name, embedding_model, doc_id, output_text, metadata)`** - Store embeddings in the database
4. **`query_index(openai_client, db_client, index_name, embedding_model, query_text, top_k)`** - Query for similar documents

## Available Implementations

### 1. ChromaDBEmbeddingStore (In-Memory)

**File:** `src/text/chroma_embedding_store.py`

An in-memory implementation using ChromaDB, suitable for development, testing, and applications that don't require persistent storage.

#### Features

- In-memory vector database (data is lost when the process ends)
- Cosine similarity metric (matching Pinecone behavior)
- Collection caching for performance
- Automatic collection creation
- Compatible with OpenAI embeddings API

#### Initialization

```python
from openai import AsyncOpenAI
from src.text.chroma_embedding_store import ChromaDBEmbeddingStore

# Initialize OpenAI client
openai_client = AsyncOpenAI(api_key="your-api-key")

# Create embedding store
embedding_store = ChromaDBEmbeddingStore(
    openai_client=openai_client,
    embedding_model="text-embedding-ada-002"  # Optional, defaults to ada-002
)
```

#### Usage Example

```python
import asyncio

async def example():
    # Store a document
    result = await embedding_store.store_index(
        openai_client=openai_client,
        db_client=None,  # ChromaDB uses internal client
        index_name="quran_verses",
        embedding_model="text-embedding-ada-002",
        doc_id="001_1_3",
        output_text="In the name of Allah, the Most Gracious, the Most Merciful.",
        metadata={
            "chapter": "001",
            "surah": "Al-Fatihah",
            "verse": "1-3"
        }
    )

    # Query for similar documents
    results = await embedding_store.query_index(
        openai_client=openai_client,
        db_client=None,
        index_name="quran_verses",
        embedding_model="text-embedding-ada-002",
        query_text="mercy of Allah",
        top_k=5
    )

    for result in results:
        print(f"ID: {result['id']}")
        print(f"Score: {result['score']:.4f}")
        print(f"Metadata: {result['metadata']}")

asyncio.run(example())
```

#### Key Characteristics

- **Persistence:** None (in-memory only)
- **Performance:** Fast for small to medium datasets
- **Scalability:** Limited by available RAM
- **Use Cases:** Development, testing, prototyping, temporary data

### 2. PineconeEmbeddingStore (Persistent)

**File:** `src/text/pinecone_embedding_store.py`

A persistent implementation using Pinecone vector database for production use.

#### Features

- Persistent storage (data survives process restarts)
- Cloud-based serverless architecture
- Automatic index creation
- AWS us-east-1 region (default)
- Cosine similarity metric

#### Initialization

```python
from openai import AsyncOpenAI
from pinecone import Pinecone
from src.text.pinecone_embedding_store import PineconeEmbeddingStore

# Initialize clients
openai_client = AsyncOpenAI(api_key="your-openai-key")
pinecone_client = Pinecone(api_key="your-pinecone-key")

# Create embedding store
embedding_store = PineconeEmbeddingStore(
    openai_client=openai_client,
    db_client=pinecone_client,
    index_name="quran-verses",
    embedding_model="text-embedding-ada-002"
)
```

#### Key Characteristics

- **Persistence:** Full (cloud-based persistent storage)
- **Performance:** Optimized for large-scale queries
- **Scalability:** Highly scalable
- **Use Cases:** Production deployments, large datasets, multi-user applications

## Comparison

| Feature | ChromaDB (In-Memory) | Pinecone |
|---------|---------------------|----------|
| Persistence | No | Yes |
| Setup Complexity | Low | Medium |
| Cost | Free | Paid (with free tier) |
| Scalability | Limited by RAM | Highly scalable |
| Best For | Development/Testing | Production |
| External Dependencies | None | Pinecone account |

## Common Metadata Structure

All implementations use the same metadata structure for Quranic verses:

```python
metadata = {
    "chapter": "001",           # File stem (e.g., "001" from "001.docx")
    "surah": "Al-Fatihah",      # Chapter name
    "verse": "1-3",             # Verse range (1-indexed)
    "text": "verse content..."  # Original text (added automatically)
}
```

## Document ID Format

Document IDs follow the pattern: `{chapter}_{start_verse}_{end_verse}`

Examples:
- `001_1_3` - Chapter 1, verses 1-3
- `002_10_15` - Chapter 2, verses 10-15

## Embedding Model

Both implementations use OpenAI's `text-embedding-ada-002` model by default:
- **Dimensions:** 1536
- **Context Length:** 8191 tokens
- **Cost:** $0.0001 per 1K tokens (as of 2024)

## Testing

Tests are available for the ChromaDB implementation:

```bash
# Run ChromaDB tests
uv run pytest tests/test_chromadb_embedding_store.py -v

# Run all tests
uv run pytest -v
```

## Complete Example

See `examples/chromadb_example.py` for a complete working example demonstrating:
- Initialization
- Storing multiple documents
- Querying with different search terms
- Processing results

Run the example:

```bash
export OPENAI_API_KEY='your-api-key'
uv run python examples/chromadb_example.py
```

## Creating Custom Implementations

To create a custom embedding store implementation:

1. Extend `TextEmbeddingStoreBase`
2. Implement all four abstract methods
3. Follow the async/await pattern used throughout the codebase
4. Return the same data structures for compatibility

Example skeleton:

```python
from src.text.text_embedding_store import TextEmbeddingStoreBase

class CustomEmbeddingStore(TextEmbeddingStoreBase):
    def __init__(self, openai_client, db_client):
        self.openai_client = openai_client
        self.db_client = db_client

    async def generate_embedding(self, openai_client, embedding_model, text):
        # Implement OpenAI embedding generation
        pass

    async def store_index(self, openai_client, db_client, index_name,
                         embedding_model, doc_id, output_text, metadata):
        # Implement storage logic
        pass

    async def query_index(self, openai_client, db_client, index_name,
                         embedding_model, query_text, top_k=5):
        # Implement query logic
        pass

    async def process_documents(self):
        # Implement document processing
        pass
```

## Performance Considerations

### ChromaDB In-Memory

- **Pros:**
  - Fast for small datasets (< 100K documents)
  - No network latency
  - Simple setup

- **Cons:**
  - Limited by available RAM
  - Data lost on restart
  - Not suitable for production

### Pinecone

- **Pros:**
  - Scales to billions of vectors
  - Persistent storage
  - Production-ready

- **Cons:**
  - Network latency
  - Requires API key and account
  - Costs scale with usage

## Future Enhancements

Potential additions to consider:

1. **Persistent ChromaDB** - Using disk-based persistence
2. **Weaviate Integration** - Another popular vector database
3. **FAISS Implementation** - For local high-performance search
4. **Batch Operations** - Optimize bulk inserts
5. **Update/Delete Operations** - Add methods for document management
