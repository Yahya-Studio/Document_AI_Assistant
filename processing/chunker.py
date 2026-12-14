"""Document chunking with metadata preservation for Arabic and English documents."""

from langchain_text_splitters import RecursiveCharacterTextSplitter

from core.exceptions import EmptyDocumentError
from core.models import ChunkMetadata, DocumentChunk, LoadedDocument
from processing.cleaner import clean_text
from utils.text_utils import detect_language


class DocumentChunker:
    """Splits cleaned document sections into overlapping chunks with rich metadata."""

    _BILINGUAL_SEPARATORS: list[str] = [
        "\n\n",
        "\n",
        "۔",
        ".",
        "؟",
        "!",
        "؛",
        "،",
        ",",
        " ",
        "",
    ]

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200) -> None:
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be strictly less than chunk_size.")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=self._BILINGUAL_SEPARATORS,
            length_function=len,
        )

    def chunk_document(
        self, loaded_doc: LoadedDocument, doc_id: str
    ) -> list[DocumentChunk]:
        """Clean and split all extracted sections into indexed DocumentChunks."""
        chunks: list[DocumentChunk] = []
        chunk_index = 0

        for section in loaded_doc.sections:
            cleaned = clean_text(section.text)
            if not cleaned:
                continue

            split_texts = self._splitter.split_text(cleaned)
            for piece in split_texts:
                piece_clean = piece.strip()
                if not piece_clean:
                    continue

                source = (
                    f"{loaded_doc.filename} (p. {section.page_number})"
                    if section.page_number is not None
                    else loaded_doc.filename
                )
                metadata = ChunkMetadata(
                    doc_id=doc_id,
                    chunk_id=f"{doc_id}_c{chunk_index:04d}",
                    filename=loaded_doc.filename,
                    file_type=loaded_doc.file_type.value,
                    source=source,
                    page_number=section.page_number,
                    chunk_index=chunk_index,
                    language=detect_language(piece_clean),
                )
                chunks.append(DocumentChunk(text=piece_clean, metadata=metadata))
                chunk_index += 1

        if not chunks:
            raise EmptyDocumentError(
                f"Document '{loaded_doc.filename}' produced no non-empty chunks after cleaning.",
                error_code="empty_document",
                details={"filename": loaded_doc.filename},
            )

        return chunks
