# Quran Text Extraction

[![CI](https://github.com/nobelk/quran-text/actions/workflows/ci.yml/badge.svg)](https://github.com/nobelk/quran-text/actions/workflows/ci.yml)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

A Python project for extracting text content from Microsoft Word documents containing the Quran in English translation by Talal Itani.

## Features

- Extract text from all `.docx` files in a directory
- Convert Word documents to plain text files (`.txt`)
- Preserve paragraph structure and formatting
- Handle Unicode content with proper UTF-8 encoding
- Comprehensive error handling and validation.

## Requirements

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) package manager

## Installation

Install dependencies using uv:

```bash
uv sync
```

Install with test dependencies:

```bash
uv sync --extra test
```

## Usage

Run the text extraction function:

```bash
uv run python -c "from src.text_extraction import extract_docx_to_txt; extract_docx_to_txt('quran-in-english-clearquran-msword-edition-allah')"
```

Or create a script to use the function:

```python
from src.text_extraction import process_document

# Extract all docx files in a directory
process_document("path/to/your/directory")
```

## Development

### Running Tests

Run all tests:

```bash
uv run pytest
```

Run tests with verbose output:

```bash
uv run pytest -v
```

Run a specific test file:

```bash
uv run pytest tests/test_text_extraction.py
```

Run a specific test:

```bash
uv run pytest tests/test_text_extraction.py::TestExtractDocxToTxt::test_extract_docx_to_txt_success
```

### Project Structure

```
quran-text/
├── src/
│   └── text_extraction.py    # Core text extraction functionality
├── tests/
│   └── test_text_extraction.py    # Unit tests
├── quran-in-english-clearquran-msword-edition-allah/
│   ├── 001.docx - 114.docx    # Quran chapters in Word format
│   └── ...
├── pyproject.toml    # Project configuration
└── README.md
```

## Data

The project includes 114 Word documents (001.docx through 114.docx) containing the complete Quran in English translation by Talal Itani, provided under Creative Commons License (Attribution-NonCommercial-NoDerivs).

## License

The Quran translation files are provided under the Creative Commons License (Attribution-NonCommercial-NoDerivs) by ClearQuran.com.