"""
Example usage of ChromaDBEmbeddingStore for storing and querying Quranic text.

This example demonstrates how to:
1. Initialize the ChromaDB embedding store
2. Store document embeddings
3. Query for similar documents

Note: This requires an OpenAI API key to be set in the environment.
"""

import asyncio
import os
from openai import AsyncOpenAI
from src.text.chroma_embedding_store import ChromaDBEmbeddingStore


async def main():
    """Main function demonstrating ChromaDB usage."""

    # Initialize OpenAI client
    # Make sure to set OPENAI_API_KEY environment variable
    openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    # Initialize ChromaDB embedding store
    embedding_store = ChromaDBEmbeddingStore(
        openai_client=openai_client,
        embedding_model="text-embedding-ada-002"
    )

    # Sample Quranic verses for demonstration
    sample_documents = [
        {
            "doc_id": "001_1_3",
            "text": "In the name of Allah, the Most Gracious, the Most Merciful. All praise belongs to Allah, Lord of all the worlds, the Most Gracious, the Most Merciful.",
            "metadata": {
                "chapter": "001",
                "surah": "Al-Fatihah",
                "verse": "1-3"
            }
        },
        {
            "doc_id": "002_1_3",
            "text": "Alif-Lam-Mim. This is the Book! There is no doubt about it—a guide for those mindful of Allah. Who believe in the unseen, establish prayer, and donate from what We have provided for them.",
            "metadata": {
                "chapter": "002",
                "surah": "Al-Baqarah",
                "verse": "1-3"
            }
        },
        {
            "doc_id": "112_1_4",
            "text": "Say, 'He is Allah—One and Indivisible; Allah—the Sustainer of all. He has never had offspring, nor was He born. And there is none comparable to Him.'",
            "metadata": {
                "chapter": "112",
                "surah": "Al-Ikhlas",
                "verse": "1-4"
            }
        }
    ]

    # Store documents in ChromaDB
    print("Storing documents in ChromaDB...")
    collection_name = "quran_verses"

    for doc in sample_documents:
        result = await embedding_store.store_index(
            openai_client=openai_client,
            db_client=None,  # ChromaDB uses internal client
            index_name=collection_name,
            embedding_model="text-embedding-ada-002",
            doc_id=doc["doc_id"],
            output_text=doc["text"],
            metadata=doc["metadata"]
        )
        print(f"  Stored {doc['doc_id']}: {'Success' if result == 1 else 'Failed'}")

    print("\nDocuments stored successfully!\n")

    # Query the collection
    print("=" * 60)
    print("Querying for similar verses...")
    print("=" * 60)

    queries = [
        "Who is Allah?",
        "How to pray?",
        "Mercy and compassion"
    ]

    for query in queries:
        print(f"\nQuery: '{query}'")
        print("-" * 60)

        results = await embedding_store.query_index(
            openai_client=openai_client,
            db_client=None,
            index_name=collection_name,
            embedding_model="text-embedding-ada-002",
            query_text=query,
            top_k=2
        )

        for i, result in enumerate(results, 1):
            print(f"\nResult {i}:")
            print(f"  ID: {result['id']}")
            print(f"  Score: {result['score']:.4f}")
            print(f"  Surah: {result['metadata'].get('surah', 'N/A')}")
            print(f"  Verse: {result['metadata'].get('verse', 'N/A')}")
            print(f"  Text: {result['metadata'].get('text', 'N/A')[:100]}...")

    print("\n" + "=" * 60)
    print("Example completed!")
    print("=" * 60)


if __name__ == "__main__":
    # Check if API key is set
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set")
        print("Please set it with: export OPENAI_API_KEY='your-api-key'")
    else:
        asyncio.run(main())
