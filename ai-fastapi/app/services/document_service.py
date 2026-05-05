from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader

from app.schemas.document_schema import DocumentIndexRequest, DocumentIndexResponse
from app.utils.text_splitter import split_text
from app.vectorstore.chroma_store import add_document_chunks, delete_document_chunks


SUPPORTED_TEXT_SUFFIXES = {".txt", ".md", ".csv"}
SUPPORTED_PDF_SUFFIXES = {".pdf"}


def index_document(request: DocumentIndexRequest) -> DocumentIndexResponse:
    """
    문서를 읽고 chunk로 분리한 뒤 Chroma Vector DB에 저장한다.

    같은 document_id로 다시 인덱싱할 경우,
    기존 chunk를 먼저 삭제한 뒤 새 chunk를 저장한다.
    """
    text = load_text_from_file(request.file_path)

    chunks = split_text(
        text=text,
        chunk_size=1000,
        chunk_overlap=150,
    )

    deleted_count = delete_document_chunks(
        company_id=request.company_id,
        document_id=request.document_id,
    )

    saved_count = add_document_chunks(
        company_id=request.company_id,
        document_id=request.document_id,
        title=request.title,
        chunks=chunks,
    )

    return DocumentIndexResponse(
        documentId=request.document_id,
        status="READY",
        chunkCount=saved_count,
        sampleChunks=chunks[:3],
    )


def load_text_from_file(file_path: str) -> str:
    """
    파일 경로를 받아 텍스트를 추출한다.

    지원 형식:
    - .txt
    - .md
    - .csv
    - .pdf
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"파일을 찾을 수 없습니다: {file_path}")

    suffix = path.suffix.lower()

    if suffix in SUPPORTED_TEXT_SUFFIXES:
        return read_text_file(path)

    if suffix in SUPPORTED_PDF_SUFFIXES:
        return read_pdf_file(path)

    raise ValueError(f"지원하지 않는 파일 형식입니다: {suffix}")


def read_text_file(path: Path) -> str:
    """
    TXT/MD/CSV 파일을 UTF-8로 읽는다.
    """
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"파일 인코딩을 읽을 수 없습니다. UTF-8 파일인지 확인하세요: {path}"
        ) from exc


def read_pdf_file(path: Path) -> str:
    """
    PDF 파일에서 텍스트를 추출한다.

    주의:
    이미지 스캔 PDF는 텍스트 추출이 안 될 수 있다.
    OCR은 MVP 범위에서 제외한다.
    """
    loader = PyPDFLoader(str(path))
    pages = loader.load()

    page_texts = []

    for page in pages:
        if page.page_content:
            page_texts.append(page.page_content)

    return "\n\n".join(page_texts)