# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

QuranLLM is an LLM-powered search system for the Quran. The project extracts text from .docx files containing Quranic text, processes it into chunks, generates embeddings using OpenAI, and stores them in Pinecone vector database for semantic search.

## Development Commands

### Package Management
This project uses `uv` as the package manager (Python 3.13+).

- Install dependencies: `uv sync`
- Add a new dependency: `uv add <package-name>`
- Run Python scripts: `uv run python <script.py>`

### Testing
- Run all tests: `pytest`
- Run a specific test file: `pytest tests/test_text_extraction.py`
- Run a specific test: `pytest tests/test_text_extraction.py::TestExtractDocxToTxt::test_extract_docx_to_txt_success`
- Run with verbose output: `pytest -v`
- Run with logging output: `pytest -s`

### Code Formatting
- Format code with Black: `black .`
- Sort imports with isort: `isort .`

## Architecture

### Core Module: `src/text/text_extraction.py`

This is the primary module containing all document processing and vector database operations.

**Key Async Processing Pattern**: The codebase uses Python's asyncio extensively for concurrent operations. Document processing (src/text/text_extraction.py:14-100) splits files into chunks and processes them in parallel using `asyncio.create_task()` and `asyncio.gather()`.

**Document Processing Flow**:
1. `process_document()` - Main entry point that orchestrates the entire pipeline
2. Reads .docx files from a directory using python-docx
3. Extracts chapter name from first line
4. Removes headers (chapter name + bismillah, except for Fatihah which only removes bismillah)
5. Splits content into chunks based on `output_file_length` parameter (default: 3 verses)
6. Concurrently processes chunks for:
   - Generating embeddings via OpenAI API
   - Storing in Pinecone vector database with metadata
   - Writing to .txt files (optional)

**Vector Database Operations**:
- `store_index()` (src/text/text_extraction.py:153-192): Creates/updates Pinecone index with embeddings
  - Uses OpenAI `text-embedding-ada-002` model (1536 dimensions)
  - Stores original text in metadata along with chapter/surah/verse info
  - Automatically creates index if it doesn't exist (AWS us-east-1, cosine metric)
- `query_index()` (src/text/text_extraction.py:247-307): Performs semantic search
  - Generates query embedding and searches for top_k matches
  - Returns results with similarity scores and metadata

**Metadata Structure**:
- `chapter`: File stem (e.g., "001" from "001.docx")
- `surah`: Chapter name extracted from first line
- `verse`: Range in format "start-end" (1-indexed)
- `text`: The actual verse text content
- Document IDs follow format: `{chapter}_{start_verse}_{end_verse}` (e.g., "001_1_3")

**Text Formatting**:
- `format_text()` (src/text/text_extraction.py:236-244): Optional formatter that replaces "N. " with "N#" for numbered verses

**File Naming Convention**:
Output files follow pattern: `{chapter_stem}-{start+1}_{min(end, total_length)}.txt`
Example: "001-1_3.txt" contains verses 1-3 from chapter 001

### Test Suite: `tests/test_text_extraction.py`

Comprehensive test coverage using pytest with mocking (unittest.mock). Tests cover:
- Document extraction with various edge cases
- File splitting with different `output_file_length` values
- Text formatting behavior
- Metadata and document ID generation
- Error handling for missing/corrupted files

Tests create temporary directories and mock the Document class to avoid requiring actual .docx files.

## Important Implementation Notes

### Handling Fatihah Chapter
The code has special logic for Al-Fatihah (src/text/text_extraction.py:54-57):
- Fatihah: Only removes first line (chapter name), keeps bismillah as verse 1
- All other chapters: Remove first two lines (chapter name + bismillah)

### Async/Await Patterns
- All file I/O and API calls are async
- Use `asyncio.to_thread()` for blocking operations like Document reading
- Batch operations with `asyncio.gather()` for parallel execution
- Tasks are tracked in lists and awaited together (see write_tasks and index_tasks patterns)

### Client Dependencies
The `process_document()` function requires:
- `ai_client`: OpenAI client instance (from openai package)
- `db_client`: Pinecone client instance (from pinecone package)

These are passed as parameters and must be initialized by the caller.

## Project Structure

```
src/
  __init__.py
  text/
    __init__.py
    text_extraction.py    # Core document processing and vector DB operations
tests/
  __init__.py
  test_text_extraction.py # Comprehensive test suite
main.py                   # Entry point placeholder
```

## Dependencies

Key packages (see pyproject.toml):
- `openai>=2.8.1` - OpenAI API client for embeddings
- `python-docx>=1.2.0` - Reading .docx files
- `pinecone` - Vector database operations (implied dependency)
- `pytest>=9.0.1` - Testing framework
- `black>=25.11.0` - Code formatting
- `isort>=7.0.0` - Import sorting
- `asyncio>=4.0.0` - Async operations