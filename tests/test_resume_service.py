from unittest.mock import Mock, patch

import pytest
from pypdf.errors import WrongPasswordError

from services.resume_service import ResumeProcessingError, extract_resume_text


def test_extracts_text_from_pdf() -> None:
    reader = Mock()
    reader.is_encrypted = False
    reader.pages = [Mock(extract_text=Mock(return_value="Python developer resume"))]
    with patch("services.resume_service.PdfReader", return_value=reader):
        result = extract_resume_text(b"%PDF-1.7 sample", "resume.pdf", 5)
    assert result == "Python developer resume"


def test_rejects_non_pdf_and_oversized_files() -> None:
    with pytest.raises(ResumeProcessingError, match="Upload a PDF"):
        extract_resume_text(b"data", "resume.docx", 5)
    with pytest.raises(ResumeProcessingError, match="upload limit"):
        extract_resume_text(b"%PDF-" + b"x" * 20, "resume.pdf", 0.00001)


def test_rejects_password_protected_pdf() -> None:
    reader = Mock()
    reader.is_encrypted = True
    reader.decrypt.return_value = 0
    with (
        patch("services.resume_service.PdfReader", return_value=reader),
        pytest.raises(ResumeProcessingError, match="password-protected"),
    ):
        extract_resume_text(b"%PDF-1.7 sample", "resume.pdf", 5)


def test_reports_password_error_raised_during_pdf_decryption() -> None:
    reader = Mock()
    reader.is_encrypted = True
    reader.decrypt.side_effect = WrongPasswordError("password required")
    with (
        patch("services.resume_service.PdfReader", return_value=reader),
        pytest.raises(ResumeProcessingError, match="password-protected"),
    ):
        extract_resume_text(b"%PDF-1.7 sample", "resume.pdf", 5)


def test_rejects_pdfs_without_extractable_text() -> None:
    reader = Mock()
    reader.is_encrypted = False
    reader.pages = [Mock(extract_text=Mock(return_value=""))]
    with (
        patch("services.resume_service.PdfReader", return_value=reader),
        pytest.raises(ResumeProcessingError, match="No selectable text"),
    ):
        extract_resume_text(b"%PDF-1.7 sample", "resume.pdf", 5)
