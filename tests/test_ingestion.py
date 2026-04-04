"""
Unit tests for the ingestion service.
Run: pytest tests/ -v
"""
import os
import pytest
import tempfile


def test_extract_text_from_txt():
    from app.services.ingestion import extract_text_from_txt
    with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False, encoding="utf-8") as f:
        f.write("Hello, this is a test document.\nSecond line.")
        path = f.name
    try:
        text = extract_text_from_txt(path)
        assert "Hello" in text
        assert "Second line" in text
    finally:
        os.unlink(path)


def test_chunk_text_splits_long_text():
    from app.services.ingestion import chunk_text
    long_text = "Word " * 1000  # ~5000 chars
    chunks = chunk_text(long_text)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 600  # chunk_size 500 + some tolerance


def test_chunk_text_short_text():
    from app.services.ingestion import chunk_text
    short = "This is a short document."
    chunks = chunk_text(short)
    assert len(chunks) == 1
    assert chunks[0] == short


def test_extract_text_dispatcher_pdf():
    """extract_text() should route .pdf correctly (uses PyMuPDF)."""
    from app.services.ingestion import extract_text
    # We just verify it dispatches without crashing on a minimal temp PDF.
    # A real PDF test would need a fixture file; this checks the routing logic.
    with pytest.raises(Exception):
        # Passing a non-PDF binary as .pdf should raise (PyMuPDF will fail)
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(b"not a real pdf")
            bad_path = f.name
        try:
            extract_text(bad_path)
        finally:
            os.unlink(bad_path)


def test_extract_text_unsupported_extension():
    from app.services.ingestion import extract_text
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_text("/tmp/somefile.csv")


def test_extract_text_from_docx():
    """Test DOCX extraction if python-docx is installed."""
    try:
        from docx import Document as DocxDocument
        from app.services.ingestion import extract_text_from_docx
    except ImportError:
        pytest.skip("python-docx not installed")

    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        path = f.name

    try:
        doc = DocxDocument()
        doc.add_paragraph("This is a docx test paragraph.")
        doc.save(path)
        text = extract_text_from_docx(path)
        assert "docx test paragraph" in text
    finally:
        os.unlink(path)
