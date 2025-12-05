import asyncio
import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, Mock, mock_open, patch

import pytest
from docx import Document

from src.text.text_extraction import (
    format_text,
    get_document_id,
    get_document_metadata,
    process_document,
)


class TestExtractDocxToTxt:

    def test_extract_docx_to_txt_success(self):
        """Test successful extraction of docx files to txt files"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            docx_file = temp_path / "test.docx"
            data_path = Path("data")

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            mock_paragraph1 = Mock()
            mock_paragraph1.text = "First paragraph"
            mock_paragraph2 = Mock()
            mock_paragraph2.text = "Second paragraph"
            mock_doc.paragraphs = [mock_header1, mock_header2, mock_paragraph1, mock_paragraph2]

            # Mock clients
            mock_ai_client = Mock()
            mock_db_client = Mock()

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        write_output_file=True,
                    )
                )

                # Naming: test-{start+1}_{min(start+output_file_length, total_content)}.txt
                # With start=0, output_file_length=3, total=2: test-1_2.txt
                txt_file = data_path / "test-1_2.txt"
                assert txt_file.exists()

                with open(txt_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    assert content == "First paragraph\nSecond paragraph"

                # Clean up created file
                txt_file.unlink()

    def test_extract_docx_to_txt_nonexistent_directory(self):
        """Test behavior when directory doesn't exist"""
        mock_ai_client = Mock()
        mock_db_client = Mock()

        with pytest.raises(
            FileNotFoundError, match="Directory '/nonexistent/path' does not exist"
        ):
            asyncio.run(
                process_document(
                    mock_ai_client,
                    mock_db_client,
                    "test-model",
                    "/nonexistent/path",
                    "test-index",
                )
            )

    def test_extract_docx_to_txt_not_a_directory(self):
        """Test behavior when path is not a directory"""
        mock_ai_client = Mock()
        mock_db_client = Mock()

        with tempfile.NamedTemporaryFile() as temp_file:
            with pytest.raises(
                NotADirectoryError, match=f"'{temp_file.name}' is not a directory"
            ):
                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        temp_file.name,
                        "test-index",
                    )
                )

    def test_extract_docx_to_txt_no_docx_files(self, caplog):
        """Test behavior when no .docx files are found"""
        mock_ai_client = Mock()
        mock_db_client = Mock()

        with tempfile.TemporaryDirectory() as temp_dir:
            (Path(temp_dir) / "test.txt").touch()

            asyncio.run(
                process_document(
                    mock_ai_client, mock_db_client, "test-model", temp_dir, "test-index"
                )
            )

            assert f"No .docx files found in '{temp_dir}'" in caplog.text

    def test_extract_docx_to_txt_multiple_files(self):
        """Test extraction of multiple docx files"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            docx_file1 = temp_path / "test1.docx"
            docx_file2 = temp_path / "test2.docx"
            data_path = Path("data")

            mock_doc1 = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1_1 = Mock()
            mock_header1_1.text = "Test Chapter 1"
            mock_header1_2 = Mock()
            mock_header1_2.text = "Bismillah"
            mock_paragraph1 = Mock()
            mock_paragraph1.text = "Content of file 1"
            mock_doc1.paragraphs = [mock_header1_1, mock_header1_2, mock_paragraph1]

            mock_doc2 = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header2_1 = Mock()
            mock_header2_1.text = "Test Chapter 2"
            mock_header2_2 = Mock()
            mock_header2_2.text = "Bismillah"
            mock_paragraph2 = Mock()
            mock_paragraph2.text = "Content of file 2"
            mock_doc2.paragraphs = [mock_header2_1, mock_header2_2, mock_paragraph2]

            mock_ai_client = Mock()
            mock_db_client = Mock()

            def mock_document_side_effect(file_path):
                if "test1.docx" in str(file_path):
                    return mock_doc1
                elif "test2.docx" in str(file_path):
                    return mock_doc2
                return Mock()

            with patch(
                "src.text.text_extraction.Document", side_effect=mock_document_side_effect
            ):
                docx_file1.touch()
                docx_file2.touch()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        write_output_file=True,
                    )
                )

                # With start=0, output_file_length=3, total=1: test1-1_1.txt, test2-1_1.txt
                txt_file1 = data_path / "test1-1_1.txt"
                txt_file2 = data_path / "test2-1_1.txt"

                assert txt_file1.exists()
                assert txt_file2.exists()

                with open(txt_file1, "r", encoding="utf-8") as f:
                    assert f.read() == "Content of file 1"

                with open(txt_file2, "r", encoding="utf-8") as f:
                    assert f.read() == "Content of file 2"

                # Clean up
                txt_file1.unlink()
                txt_file2.unlink()

    def test_extract_docx_to_txt_document_error(self, caplog):
        """Test behavior when Document reading fails"""
        mock_ai_client = Mock()
        mock_db_client = Mock()

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            docx_file = temp_path / "corrupted.docx"
            docx_file.touch()

            with patch(
                "src.text.text_extraction.Document", side_effect=Exception("Corrupted file")
            ):
                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                    )
                )

                assert "Error processing corrupted.docx: Corrupted file" in caplog.text

    def test_extract_docx_to_txt_empty_document(self):
        """Test extraction of empty docx document"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            docx_file = temp_path / "empty.docx"
            data_path = Path("data")

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Empty Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            mock_doc.paragraphs = [mock_header1, mock_header2]

            mock_ai_client = Mock()
            mock_db_client = Mock()

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        write_output_file=True,
                    )
                )

                # With empty document, no file should be created since start >= len(text_content)
                txt_file = data_path / "empty-1_3.txt"
                # Empty documents don't create files due to the while loop condition
                assert not txt_file.exists()

    def test_format_text(self):
        text = []
        text.append("line 0")
        text.append("line 0.0")
        text.append("1. line 1.")
        text.append("2. line 2.")
        formatted_text = format_text(text)
        assert formatted_text[0] == "line 0"
        assert formatted_text[1] == "line 0.0"
        assert formatted_text[2] == "1# line 1."
        assert formatted_text[3] == "2# line 2."

    def test_extract_docx_to_txt_preserves_empty_paragraphs(self):
        """Test that empty paragraphs are preserved as empty lines"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            docx_file = temp_path / "test.docx"
            data_path = Path("data")

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            mock_paragraph1 = Mock()
            mock_paragraph1.text = "First paragraph"
            mock_paragraph2 = Mock()
            mock_paragraph2.text = ""
            mock_paragraph3 = Mock()
            mock_paragraph3.text = "Third paragraph"
            mock_doc.paragraphs = [mock_header1, mock_header2, mock_paragraph1, mock_paragraph2, mock_paragraph3]

            mock_ai_client = Mock()
            mock_db_client = Mock()

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        write_output_file=True,
                    )
                )

                # New naming: test-1_3.txt
                txt_file = data_path / "test-1_3.txt"
                assert txt_file.exists()

                with open(txt_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    assert content == "First paragraph\n\nThird paragraph"

                # Clean up
                txt_file.unlink()

    def test_extract_docx_to_txt_with_custom_file_length(self):
        """Test file splitting with custom file_length parameter"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "test.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            paragraphs = [mock_header1, mock_header2]
            for i in range(7):
                p = Mock()
                p.text = f"Line {i+1}"
                paragraphs.append(p)
            mock_doc.paragraphs = paragraphs

            mock_ai_client = Mock()
            mock_db_client = Mock()

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=2,
                        write_output_file=True,
                    )
                )

                # With 7 lines and output_file_length=2:
                # Chunk 1: start=0, total=7, file: test-1_{min(2,7)}=test-1_2.txt
                # Chunk 2: start=2, total=7, file: test-3_{min(4,7)}=test-3_4.txt
                # Chunk 3: start=4, total=7, file: test-5_{min(6,7)}=test-5_6.txt
                # Chunk 4: start=6, total=7, file: test-7_{min(8,7)}=test-7_7.txt (only 1 line)
                txt_file1 = data_path / "test-1_2.txt"
                txt_file2 = data_path / "test-3_4.txt"
                txt_file3 = data_path / "test-5_6.txt"
                txt_file4 = data_path / "test-7_7.txt"

                assert txt_file1.exists()
                assert txt_file2.exists()
                assert txt_file3.exists()
                assert txt_file4.exists()

                with open(txt_file1, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 1\nLine 2"

                with open(txt_file2, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 3\nLine 4"

                with open(txt_file3, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 5\nLine 6"

                with open(txt_file4, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 7"

                # Clean up
                txt_file1.unlink()
                txt_file2.unlink()
                txt_file3.unlink()
                txt_file4.unlink()

    def test_extract_docx_to_txt_with_single_line_per_file(self):
        """Test file splitting with output_file_length=1"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "test.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            paragraphs = [mock_header1, mock_header2]
            for i in range(3):
                p = Mock()
                p.text = f"Line {i+1}"
                paragraphs.append(p)
            mock_doc.paragraphs = paragraphs

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                mock_ai_client = Mock()
                mock_db_client = Mock()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=1,
                        write_output_file=True,
                    )
                )

                # New naming: test-1_1.txt (start+1=1, start+output_file_length=0+1=1)
                # test-2_2.txt (start+1=2, start+output_file_length=1+1=2), etc.
                txt_file1 = data_path / "test-1_1.txt"
                txt_file2 = data_path / "test-2_2.txt"
                txt_file3 = data_path / "test-3_3.txt"

                assert txt_file1.exists()
                assert txt_file2.exists()
                assert txt_file3.exists()

                with open(txt_file1, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 1"

                with open(txt_file2, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 2"

                with open(txt_file3, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 3"

                # Clean up
                txt_file1.unlink()
                txt_file2.unlink()
                txt_file3.unlink()

    def test_extract_docx_to_txt_with_format_content_enabled(self):
        """Test extraction with format_content=True"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "test.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            mock_paragraph1 = Mock()
            mock_paragraph1.text = "1. First verse"
            mock_paragraph2 = Mock()
            mock_paragraph2.text = "2. Second verse"
            mock_paragraph3 = Mock()
            mock_paragraph3.text = "3. Third verse"
            mock_doc.paragraphs = [mock_header1, mock_header2, mock_paragraph1, mock_paragraph2, mock_paragraph3]

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                mock_ai_client = Mock()
                mock_db_client = Mock()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=3,
                        format_content=True,
                        write_output_file=True,
                    )
                )

                # New naming: test-1_3.txt
                txt_file = data_path / "test-1_3.txt"
                assert txt_file.exists()

                with open(txt_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    assert content == "1# First verse\n2# Second verse\n3# Third verse"

                # Clean up
                txt_file.unlink()

    def test_extract_docx_to_txt_with_format_content_disabled(self):
        """Test extraction with format_content=False (default)"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "test.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            mock_paragraph1 = Mock()
            mock_paragraph1.text = "1. First verse"
            mock_paragraph2 = Mock()
            mock_paragraph2.text = "2. Second verse"
            mock_doc.paragraphs = [mock_header1, mock_header2, mock_paragraph1, mock_paragraph2]

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                mock_ai_client = Mock()
                mock_db_client = Mock()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=2,
                        format_content=False,
                        write_output_file=True,
                    )
                )

                # New naming: test-1_2.txt
                txt_file = data_path / "test-1_2.txt"
                assert txt_file.exists()

                with open(txt_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    # Should NOT be formatted (no # replacement)
                    assert content == "1. First verse\n2. Second verse"

                # Clean up
                txt_file.unlink()

    def test_extract_docx_to_txt_format_content_with_mixed_content(self):
        """Test format_content with both numbered and non-numbered lines"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "test.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            paragraphs = [mock_header1, mock_header2]
            p0 = Mock()
            p0.text = "Header text"
            p1 = Mock()
            p1.text = "1. First verse"
            p2 = Mock()
            p2.text = "2. Second verse"
            p3 = Mock()
            p3.text = "Footer text"
            paragraphs.extend([p0, p1, p2, p3])
            mock_doc.paragraphs = paragraphs

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                mock_ai_client = Mock()
                mock_db_client = Mock()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=4,
                        format_content=True,
                        write_output_file=True,
                    )
                )

                # New naming: test-1_4.txt
                txt_file = data_path / "test-1_4.txt"
                assert txt_file.exists()

                with open(txt_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    assert (
                        content
                        == "Header text\n1# First verse\n2# Second verse\nFooter text"
                    )

                # Clean up
                txt_file.unlink()


class TestFormatText:
    """Test suite for the format_text function"""

    def test_format_text_with_empty_list(self):
        """Test format_text with empty input"""
        result = format_text([])
        assert result == []

    def test_format_text_with_empty_string(self):
        """Test format_text with empty string in list - should return empty string"""
        result = format_text([""])
        assert result == [""]

    def test_format_text_with_single_digit_lines(self):
        """Test format_text with single digit numbered lines"""
        text = ["1. First", "2. Second", "9. Ninth"]
        result = format_text(text)
        assert result == ["1# First", "2# Second", "9# Ninth"]

    def test_format_text_with_multi_digit_lines(self):
        """Test format_text with multi-digit numbered lines"""
        text = ["10. Tenth", "99. Ninety-ninth", "100. Hundredth"]
        result = format_text(text)
        assert result == ["10# Tenth", "99# Ninety-ninth", "100# Hundredth"]

    def test_format_text_with_non_numbered_lines(self):
        """Test format_text with lines that don't start with digits"""
        text = ["Header", "Some text", "Another line"]
        result = format_text(text)
        assert result == ["Header", "Some text", "Another line"]

    def test_format_text_with_digit_but_no_period(self):
        """Test format_text with digits but no period - produces incorrect output"""
        text = ["1 First"]
        result = format_text(text)
        # When period is not found, find() returns -1, creating text[0:-1] + "#" + text[0:]
        # This test documents the current buggy behavior
        assert result == ["1 Firs#1 First"]

    def test_format_text_preserves_multiple_periods(self):
        """Test format_text preserves content after first period"""
        text = ["1. This is a sentence. With more periods."]
        result = format_text(text)
        assert result == ["1# This is a sentence. With more periods."]

    def test_format_text_with_spaces_after_number(self):
        """Test format_text with spaces between number and period"""
        text = ["1. First verse"]
        result = format_text(text)
        assert result == ["1# First verse"]


class TestFileSplittingIntegration:
    """Integration tests for file splitting with format_content"""

    def test_extract_with_splitting_and_formatting(self):
        """Test file splitting combined with formatting"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "quran.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Quran"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            paragraphs = [mock_header1, mock_header2]
            for i in range(5):
                p = Mock()
                p.text = f"{i+1}. {['First', 'Second', 'Third', 'Fourth', 'Fifth'][i]} verse"
                paragraphs.append(p)
            mock_doc.paragraphs = paragraphs

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                mock_ai_client = Mock()
                mock_db_client = Mock()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=2,
                        format_content=True,
                        write_output_file=True,
                    )
                )

                # With 5 lines and output_file_length=2:
                # Chunk 1: start=0, file: quran-1_{min(2,5)}=quran-1_2.txt
                # Chunk 2: start=2, file: quran-3_{min(4,5)}=quran-3_4.txt
                # Chunk 3: start=4, file: quran-5_{min(6,5)}=quran-5_5.txt (only 1 line)
                txt_file1 = data_path / "quran-1_2.txt"
                txt_file2 = data_path / "quran-3_4.txt"
                txt_file3 = data_path / "quran-5_5.txt"

                assert txt_file1.exists()
                assert txt_file2.exists()
                assert txt_file3.exists()

                with open(txt_file1, "r", encoding="utf-8") as f:
                    assert f.read() == "1# First verse\n2# Second verse"

                with open(txt_file2, "r", encoding="utf-8") as f:
                    assert f.read() == "3# Third verse\n4# Fourth verse"

                with open(txt_file3, "r", encoding="utf-8") as f:
                    assert f.read() == "5# Fifth verse"

                # Clean up
                txt_file1.unlink()
                txt_file2.unlink()
                txt_file3.unlink()

    def test_extract_with_large_file_length(self):
        """Test when file_length is larger than content"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "test.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            paragraphs = [mock_header1, mock_header2]
            p0 = Mock()
            p0.text = "Line 1"
            p1 = Mock()
            p1.text = "Line 2"
            paragraphs.extend([p0, p1])
            mock_doc.paragraphs = paragraphs

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                mock_ai_client = Mock()
                mock_db_client = Mock()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=10,
                        write_output_file=True,
                    )
                )

                # With 2 lines and output_file_length=10:
                # Only one chunk: start=0, file: test-1_{min(10,2)}=test-1_2.txt
                txt_file = data_path / "test-1_2.txt"
                assert txt_file.exists()

                # Should only create one file with all content
                txt_file2 = data_path / "test-3_2.txt"
                assert not txt_file2.exists()

                with open(txt_file, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 1\nLine 2"

                # Clean up
                txt_file.unlink()

    def test_extract_file_naming_with_splitting(self):
        """Test correct file naming convention when splitting"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "001.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Chapter 001"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            paragraphs = [mock_header1, mock_header2]
            for i in range(6):
                p = Mock()
                p.text = f"Verse {i+1}"
                paragraphs.append(p)
            mock_doc.paragraphs = paragraphs

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                mock_ai_client = Mock()
                mock_db_client = Mock()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=3,
                        write_output_file=True,
                    )
                )

                # New naming: 001-1_3.txt (start+1=1, start+output_file_length=0+3=3)
                # 001-4_6.txt (start+1=4, start+output_file_length=3+3=6)
                txt_file1 = data_path / "001-1_3.txt"
                txt_file2 = data_path / "001-4_6.txt"

                assert txt_file1.exists()
                assert txt_file2.exists()

                with open(txt_file1, "r", encoding="utf-8") as f:
                    assert f.read() == "Verse 1\nVerse 2\nVerse 3"

                with open(txt_file2, "r", encoding="utf-8") as f:
                    assert f.read() == "Verse 4\nVerse 5\nVerse 6"

                # Clean up
                txt_file1.unlink()
                txt_file2.unlink()

    def test_extract_with_empty_paragraphs_and_splitting(self):
        """Test file splitting preserves empty paragraphs"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_path = Path("data")

            docx_file = temp_path / "test.docx"

            mock_doc = Mock()
            # Add chapter name and bismillah (will be removed by line 54)
            mock_header1 = Mock()
            mock_header1.text = "Test Chapter"
            mock_header2 = Mock()
            mock_header2.text = "Bismillah"
            paragraphs = [mock_header1, mock_header2]
            p0 = Mock()
            p0.text = "Line 1"
            p1 = Mock()
            p1.text = ""
            p2 = Mock()
            p2.text = "Line 3"
            p3 = Mock()
            p3.text = ""
            p4 = Mock()
            p4.text = "Line 5"
            paragraphs.extend([p0, p1, p2, p3, p4])
            mock_doc.paragraphs = paragraphs

            with patch("src.text.text_extraction.Document", return_value=mock_doc):
                docx_file.touch()

                mock_ai_client = Mock()
                mock_db_client = Mock()

                asyncio.run(
                    process_document(
                        mock_ai_client,
                        mock_db_client,
                        "test-model",
                        str(temp_path),
                        "test-index",
                        output_file_length=3,
                        write_output_file=True,
                    )
                )

                # With 5 lines and output_file_length=3:
                # Chunk 1: start=0, file: test-1_{min(3,5)}=test-1_3.txt
                # Chunk 2: start=3, file: test-4_{min(6,5)}=test-4_5.txt (only 2 lines)
                txt_file1 = data_path / "test-1_3.txt"
                txt_file2 = data_path / "test-4_5.txt"

                assert txt_file1.exists()
                assert txt_file2.exists()

                with open(txt_file1, "r", encoding="utf-8") as f:
                    assert f.read() == "Line 1\n\nLine 3"

                with open(txt_file2, "r", encoding="utf-8") as f:
                    assert f.read() == "\nLine 5"

                # Clean up
                txt_file1.unlink()
                txt_file2.unlink()


class TestGetDocumentMetadata:
    """Test suite for the get_document_metadata function"""

    def test_get_document_metadata_basic(self):
        """Test get_document_metadata with basic inputs"""
        docx_file = Path("/test/path/001.docx")
        chapter_name = "Al-Fatihah"
        start = 0
        end = 3
        text_content = ["Al-Fatihah", "1. Verse 1", "2. Verse 2", "3. Verse 3"]

        result = asyncio.run(
            get_document_metadata(docx_file, chapter_name, end, start, text_content)
        )

        assert result == {
            "chapter": "001",
            "surah": "Al-Fatihah",
            "verse": "1-3",
        }

    def test_get_document_metadata_with_end_exceeding_content_length(self):
        """Test get_document_metadata when end exceeds text_content length"""
        docx_file = Path("/test/path/002.docx")
        chapter_name = "Al-Baqarah"
        start = 0
        end = 10
        text_content = ["Al-Baqarah", "1. Verse 1", "2. Verse 2"]

        result = asyncio.run(
            get_document_metadata(docx_file, chapter_name, end, start, text_content)
        )

        # Should use min(end, len(text_content)) = min(10, 3) = 3
        assert result == {
            "chapter": "002",
            "surah": "Al-Baqarah",
            "verse": "1-3",
        }

    def test_get_document_metadata_with_nonzero_start(self):
        """Test get_document_metadata with non-zero start position"""
        docx_file = Path("/test/path/114.docx")
        chapter_name = "An-Nas"
        start = 3
        end = 6
        text_content = ["An-Nas", "1. V1", "2. V2", "3. V3", "4. V4", "5. V5", "6. V6"]

        result = asyncio.run(
            get_document_metadata(docx_file, chapter_name, end, start, text_content)
        )

        assert result == {
            "chapter": "114",
            "surah": "An-Nas",
            "verse": "4-6",
        }

    def test_get_document_metadata_single_verse(self):
        """Test get_document_metadata with single verse (start + 1 == end)"""
        docx_file = Path("/test/path/001.docx")
        chapter_name = "Al-Fatihah"
        start = 0
        end = 1
        text_content = ["Al-Fatihah", "1. First verse"]

        result = asyncio.run(
            get_document_metadata(docx_file, chapter_name, end, start, text_content)
        )

        assert result == {
            "chapter": "001",
            "surah": "Al-Fatihah",
            "verse": "1-1",
        }

    def test_get_document_metadata_with_empty_content(self):
        """Test get_document_metadata with empty text_content"""
        docx_file = Path("/test/path/test.docx")
        chapter_name = "Test"
        start = 0
        end = 3
        text_content = []

        result = asyncio.run(
            get_document_metadata(docx_file, chapter_name, end, start, text_content)
        )

        # min(end, len(text_content)) = min(3, 0) = 0
        assert result == {
            "chapter": "test",
            "surah": "Test",
            "verse": "1-0",
        }

    def test_get_document_metadata_preserves_chapter_filename(self):
        """Test that chapter field uses file stem correctly"""
        docx_file = Path("/some/path/my-chapter-name.docx")
        chapter_name = "Chapter Title"
        start = 2
        end = 5
        text_content = ["Title", "V1", "V2", "V3", "V4", "V5"]

        result = asyncio.run(
            get_document_metadata(docx_file, chapter_name, end, start, text_content)
        )

        assert result == {
            "chapter": "my-chapter-name",
            "surah": "Chapter Title",
            "verse": "3-5",
        }


class TestGetDocumentId:
    """Test suite for the get_document_id function"""

    def test_get_document_id_basic(self):
        """Test get_document_id with basic inputs"""
        docx_file = Path("/test/path/001.docx")
        start = 0
        end = 3
        text_content = ["Al-Fatihah", "1. Verse 1", "2. Verse 2", "3. Verse 3"]

        result = asyncio.run(get_document_id(docx_file, end, start, text_content))

        assert result == "001_1_3"

    def test_get_document_id_with_end_exceeding_content_length(self):
        """Test get_document_id when end exceeds text_content length"""
        docx_file = Path("/test/path/002.docx")
        start = 0
        end = 10
        text_content = ["Al-Baqarah", "1. Verse 1", "2. Verse 2"]

        result = asyncio.run(get_document_id(docx_file, end, start, text_content))

        # Should use min(end, len(text_content)) = min(10, 3) = 3
        assert result == "002_1_3"

    def test_get_document_id_with_nonzero_start(self):
        """Test get_document_id with non-zero start position"""
        docx_file = Path("/test/path/114.docx")
        start = 3
        end = 6
        text_content = ["An-Nas", "1. V1", "2. V2", "3. V3", "4. V4", "5. V5", "6. V6"]

        result = asyncio.run(get_document_id(docx_file, end, start, text_content))

        assert result == "114_4_6"

    def test_get_document_id_single_verse(self):
        """Test get_document_id with single verse"""
        docx_file = Path("/test/path/001.docx")
        start = 0
        end = 1
        text_content = ["Al-Fatihah", "1. First verse"]

        result = asyncio.run(get_document_id(docx_file, end, start, text_content))

        assert result == "001_1_1"

    def test_get_document_id_with_empty_content(self):
        """Test get_document_id with empty text_content"""
        docx_file = Path("/test/path/test.docx")
        start = 0
        end = 3
        text_content = []

        result = asyncio.run(get_document_id(docx_file, end, start, text_content))

        # min(end, len(text_content)) = min(3, 0) = 0
        assert result == "test_1_0"

    def test_get_document_id_preserves_filename(self):
        """Test that document ID uses file stem correctly"""
        docx_file = Path("/some/path/my-custom-file.docx")
        start = 5
        end = 10
        text_content = ["Header"] + [f"Verse {i}" for i in range(1, 11)]

        result = asyncio.run(get_document_id(docx_file, end, start, text_content))

        assert result == "my-custom-file_6_10"

    def test_get_document_id_large_numbers(self):
        """Test get_document_id with large verse numbers"""
        docx_file = Path("/test/path/002.docx")
        start = 99
        end = 105
        text_content = ["Header"] + [f"Verse {i}" for i in range(1, 286)]

        result = asyncio.run(get_document_id(docx_file, end, start, text_content))

        assert result == "002_100_105"

    def test_get_document_id_boundary_case(self):
        """Test get_document_id when end equals content length"""
        docx_file = Path("/test/path/test.docx")
        start = 0
        end = 5
        text_content = ["H", "V1", "V2", "V3", "V4"]

        result = asyncio.run(get_document_id(docx_file, end, start, text_content))

        # min(5, 5) = 5
        assert result == "test_1_5"
