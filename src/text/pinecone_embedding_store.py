from src.text.text_embedding_store import TextEmbeddingStoreBase
from src.text.embedding_util import generate_embedding

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, List
from text_extraction import get_file_content, get_document_id, get_document_metadata, write_file, write_processed_file
from pinecone import ServerlessSpec

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)

class PineConceptEmbeddingStore(TextEmbeddingStoreBase):
    def __init__(self, openai_client: Any, db_client: Any, index_name: str, embedding_model: str):
        self.openai_client = openai_client
        self.db_client = db_client
        self.index_name = index_name
        self.embedding_model = embedding_model

    async def process_documents(self, directory_path):
        chapter_name, text_content = get_file_content(directory_path)
        index_tasks = []
        for doc_id, metadata, output_text in text_content:
            index_tasks.append(asyncio.create_task(self.store_index(doc_id, metadata, output_text)))
        await self.index_processed_file(chapter_name, self.create_index, index_tasks)


    async def store_index(self, doc_id: str, output_text: str, metadata: Dict[str, str]):
        try:
            embedding = await generate_embedding(
                self.openai_client, self.embedding_model, output_text
            )
            # Prepare metadata
            if metadata is None:
                metadata = {}
            metadata["text"] = output_text  # Store original text in metadata

            existing_indexes = [idx.name for idx in self.db_client.list_indexes()]

            if self.index_name not in existing_indexes:
                self.db_client.create_index(
                    name=self.index_name,
                    dimension=1536,  # embedding_dimensions
                    metric="cosine",
                    spec=ServerlessSpec(cloud="aws", region="us-east-1"),
                )
                logging.debug(f"Created new Pinecone index: {self.index_name}")

            index = self.db_client.Index(self.index_name)
            index.upsert(
                vectors=[{"id": doc_id, "values": embedding, "metadata": metadata}]
            )

            logging.debug(f"Stored embedding for doc_id: {doc_id}")
            return 1
        except Exception as e:
            logging.error(f"Error storing index for doc_id {doc_id}: {str(e)}")
            return 0

    async def write_file(
            output_text: str, start: int, original_file_name: str, total_content_length: int,
            output_file_length: int = 3
    ):
        txt_file_path = Path("data") / (
                original_file_name
                + "-"
                + str(start + 1)
                + "_"
                + str(min(start + output_file_length, total_content_length))
                + ".txt"
        )
        try:
            with open(txt_file_path, "w", encoding="utf-8") as txt_file:
                txt_file.write(output_text)
            return 1
        except Exception as e:
            logging.error(f"Error processing {txt_file_path}: {str(e)}")
            return 0

    def format_text(text_content: List[str]) -> List[str]:
        formatted_text_content = []
        for text in text_content:
            if text and text[0].isdigit():
                index = text.find(".")
                formatted_text_content.append(text[0:index] + "#" + text[index + 1:])
            else:
                formatted_text_content.append(text)
        return formatted_text_content
