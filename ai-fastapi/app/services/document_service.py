# 문서 처리 로직
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader

from app.schemas.document_schema import DocumentIndexRequest, DocumentIndexResponse
from app.utils.text_splitter import split_text


SUPPORTED_TEXT_SUFFIXES = {".txt", ".md", ".csv"}
SUPPORTED_PDF_SUFFIXES = {".pdf"}


def index_document(request: DocumentIndexRequest) -> DocumentIndexResponse:
    """
    문서를 읽고 chunk로 분리한다.

    현재 단계에서는 Vector DB에 저장하지 않는다.
    다음 단계에서 Chroma 저장을 붙인다.
    """
    text = load_text_from_file(request.file_path)

    chunks = split_text(
        text=text,
        chunk_size=1000,
        chunk_overlap=150,
    )

    return DocumentIndexResponse(
        documentId=request.document_id,
        status="READY",
        chunkCount=len(chunks),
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
    """
    loader = PyPDFLoader(str(path))
    pages = loader.load()

    page_texts = []

    for page in pages:
        if page.page_content:
            page_texts.append(page.page_content)

    return "\n\n".join(page_texts)