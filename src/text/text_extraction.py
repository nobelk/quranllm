import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, List

from docx import Document

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


async def process_document(
        ai_client: Any,
        db_client: Any,
        model: str,
        directory_path: str,
        index_name: str,
        output_file_length: int = 3,
        format_content: bool = False,
        write_output_file: bool = False,
) -> List[Any]:
    """
    Extract text from all .docx files in a directory and save as .txt files.

    Args:
        ai_client: OpenAI client instance
        db_client: Pinecone client instance
        model (str): Model name for embeddings
        directory_path (str): Path to the directory containing .docx files
        index_name (str): Pinecone index name
        output_file_length (int): Number of verses per chunk
        format_content (bool): Whether to format content
        write_output_file (bool): Whether to write output files

    Raises:
        FileNotFoundError: If the directory doesn't exist
        PermissionError: If there are permission issues reading/writing files
    """
    directory = Path(directory_path)

    if not directory.exists():
        raise FileNotFoundError(f"Directory '{directory_path}' does not exist")

    if not directory.is_dir():
        raise NotADirectoryError(f"'{directory_path}' is not a directory")

    docx_files = list(directory.glob("*.docx"))

    if not docx_files:
        logging.error(f"No .docx files found in '{directory_path}'")
        return []

    all_results = []
    for docx_file in docx_files:
        try:
            text_content = await get_file_content(docx_file, format_content)
            chapter_name = text_content[0].strip()
            # Removing the first two lines of each chapter (i.,e., name, bismillah) except for Fatiha
            if "fatihah" in chapter_name.lower():
                text_content = text_content[1:]
            else:
                text_content = text_content[2:]

            start = 0
            total_content_length = len(text_content)
            write_tasks = []
            processed_chunks = []
            while start < total_content_length:
                end = start + output_file_length
                output_text = "\n".join(text_content[start:end])
                metadata = await get_document_metadata(
                    docx_file, chapter_name, end, start, text_content
                )
                doc_id = await get_document_id(docx_file, end, start, text_content)
                processed_chunks.append([doc_id, metadata, output_text])

                if write_output_file:
                    write_task = asyncio.create_task(
                        write_file(output_text, start, docx_file.stem, total_content_length, output_file_length)
                    )
                    write_tasks.append(write_task)
                start += output_file_length
            await write_processed_file(chapter_name, write_output_file, write_tasks)

            logging.info(
                f"Completed processing file =====>: {docx_file.name} - {chapter_name}"
            )
            all_results.append([chapter_name, processed_chunks])

        except Exception as e:
            logging.error(f"Error processing {docx_file.name}: {str(e)}")

    return all_results


async def get_file_content(docx_file: Path, format_content: bool) -> list[Any]:
    doc = await asyncio.to_thread(Document, docx_file)
    text_content = []
    for paragraph in doc.paragraphs:
        text_content.append(paragraph.text)

    if format_content:
        text_content = format_text(text_content)
    return text_content


async def index_processed_file(
    chapter_name: str, create_index: bool, index_tasks: list[Any]
):
    if create_index and index_tasks:
        index_results = await asyncio.gather(*index_tasks)
        index_success = sum(index_results)
        logging.info(f"Indexed {chapter_name} success: {index_success}")


async def write_processed_file(
    chapter_name: str, write_output_file: bool, write_tasks: list[Any]
):
    if write_output_file and write_tasks:
        write_results = await asyncio.gather(*write_tasks)
        write_success = sum(write_results)
        logging.info(f"Written {chapter_name} success: {write_success}")


async def get_document_metadata(
    docx_file: Path,
    chapter_name: str,
    end: int,
    start: int,
    text_content: list[Any] | list[str],
) -> dict[str, str]:
    metadata = {
        "chapter": docx_file.stem,
        "surah": chapter_name,
        "verse": str(start + 1) + "-" + str(min(end, len(text_content))),
    }
    return metadata


async def get_document_id(
    docx_file: Path, end: int, start: int, text_content: list[Any] | list[str]
) -> str:
    doc_id = f"{docx_file.stem}_{start + 1}_{min(end, len(text_content))}"
    return doc_id


async def write_file(
    output_text: str, start: int, original_file_name: str, total_content_length: int, output_file_length: int = 3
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
            formatted_text_content.append(text[0:index] + "#" + text[index + 1 :])
        else:
            formatted_text_content.append(text)
    return formatted_text_content