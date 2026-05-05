from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[str]:
    """
    긴 텍스트를 RAG 검색에 적합한 작은 chunk로 나눈다.

    chunk_size:
        한 조각의 최대 길이

    chunk_overlap:
        앞뒤 chunk가 겹치는 길이.
        문맥이 끊기는 것을 줄이기 위해 사용한다.
    """
    if not text or not text.strip():
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ".", " ", ""],
    )

    chunks = splitter.split_text(text)

    return [chunk.strip() for chunk in chunks if chunk.strip()]