import asyncio
import logging
import os

from openai import AsyncOpenAI
from pinecone import Pinecone

from src.text.text_extraction import process_document
from src.text.pinecone_embedding_store import PineConceptEmbeddingStore

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


async def main():
    try:
        # Use a breakpoint in the code line below to debug your script.
        logging.info(
            f"Analyzing files under data directory"
        )  # Press ⌘F8 to toggle the breakpoint.
        vectorstore_index = os.getenv("VECTOR_STORE_INDEX")
        ai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        vectordb_client = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
        await process_document(
            ai_client=ai_client,
            db_client=vectordb_client,
            embedding_model="text-embedding-3-small",
            directory_path="data",
            vector_store_index=vectorstore_index,
            output_file_length=5,
            format_content=True,
            write_output_file=True,
            create_index=True,
        )

        await PineConceptEmbeddingStore.query_index(openai_client=ai_client, db_client=vectordb_client, index_name=vectorstore_index, embedding_model="text-embedding-3-small", query_text="incur debt", top_k=5)
    except TimeoutError:
        logging.error(f"Timeout error")


# Press the green button in the gutter to run the script.
if __name__ == "__main__":
    asyncio.run(main())
    logging.info("========Text extraction completed=============")
