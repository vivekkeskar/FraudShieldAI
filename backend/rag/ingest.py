import os
from pathlib import Path
from hashlib import sha256

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma

from backend.rag.embeddings import get_embeddings


BASE_DIR = Path(__file__).resolve().parents[2]

DOCUMENTS_DIR = BASE_DIR / "data" / "documents"
CHROMA_DIR = Path(
    os.getenv(
        "CHROMA_DB_PATH",
        str(BASE_DIR / "data" / "chroma_db")
    )
).resolve()

COLLECTION_NAME = "fraudshield_knowledge"


def load_documents():

    documents = []

    for file_path in sorted(DOCUMENTS_DIR.glob("*.txt")):

        content = file_path.read_text(
            encoding="utf-8"
        ).strip()

        if not content:
            continue

        documents.append(
            Document(
                page_content=content,
                metadata={
                    "source": file_path.name
                }
            )
        )

    if not documents:
        raise ValueError("No valid documents found.")

    return documents


def split_documents(documents):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=600,
        chunk_overlap=100,
        separators=["\n\n", "\n", " ", ""],
        add_start_index=True
    )

    return splitter.split_documents(documents)


def ingest_documents():

    print("Loading banking fraud documents...")

    documents = load_documents()

    print(f"Documents loaded: {len(documents)}")

    chunks = split_documents(documents)

    print(f"Total chunks generated: {len(chunks)}")

    print("\nLoading embedding model...")

    embeddings = get_embeddings()

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR)
    )

    chunk_ids = []

    for chunk in chunks:

        source = chunk.metadata["source"]
        start_index = chunk.metadata["start_index"]

        unique_content = (
            f"{source}:{start_index}:{chunk.page_content}"
        )

        chunk_id = sha256(
            unique_content.encode("utf-8")
        ).hexdigest()

        chunk_ids.append(chunk_id)

    print("\nStoring document embeddings in ChromaDB...")

    vector_store.add_documents(
        documents=chunks,
        ids=chunk_ids
    )

    existing_ids = vector_store.get(
        include=[]
    )["ids"]

    current_ids = set(chunk_ids)

    stale_ids = [
        chunk_id
        for chunk_id in existing_ids
        if chunk_id not in current_ids
    ]

    if stale_ids:
        vector_store.delete(ids=stale_ids)

    stored_count = len(
        vector_store.get(include=[])["ids"]
    )

    print(f"\nCollection: {COLLECTION_NAME}")
    print(f"Storage Path: {CHROMA_DIR}")
    print(f"Stored Chunks: {stored_count}")

    assert stored_count == len(chunks), (
        "Stored chunk count mismatch."
    )

    print("\nKnowledge base ingestion completed successfully!")


if __name__ == "__main__":
    ingest_documents()
    