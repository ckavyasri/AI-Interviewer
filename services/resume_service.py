from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError, WrongPasswordError


class ResumeProcessingError(ValueError):
    pass


def extract_resume_text(
    file_bytes: bytes,
    filename: str,
    max_upload_mb: float,
) -> str:
    if not filename.lower().endswith(".pdf"):
        raise ResumeProcessingError(
            "Upload a PDF file. Other file formats are not supported."
        )
    if not file_bytes:
        raise ResumeProcessingError("The uploaded PDF is empty.")
    if len(file_bytes) > max_upload_mb * 1024 * 1024:
        raise ResumeProcessingError(
            f"The PDF exceeds the {max_upload_mb:g} MB upload limit."
        )
    if b"%PDF-" not in file_bytes[:1024]:
        raise ResumeProcessingError("The file does not contain a valid PDF header.")

    try:
        reader = PdfReader(BytesIO(file_bytes), strict=True)
        if reader.is_encrypted and reader.decrypt("") == 0:
            raise ResumeProcessingError(
                "This PDF is password-protected. Upload an unlocked copy."
            )
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except WrongPasswordError as exc:
        raise ResumeProcessingError(
            "This PDF is password-protected. Upload an unlocked copy."
        ) from exc
    except ResumeProcessingError:
        raise
    except (PdfReadError, OSError, ValueError, TypeError) as exc:
        raise ResumeProcessingError(
            "The PDF could not be read. It may be corrupted; upload another copy."
        ) from exc

    if not text:
        raise ResumeProcessingError(
            "No selectable text was found. Scanned PDFs are not supported yet."
        )
    return text
