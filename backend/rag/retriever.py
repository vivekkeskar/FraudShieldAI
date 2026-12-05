from functools import lru_cache

from langchain_chroma import Chroma

from backend.rag.embeddings import get_embeddings
from backend.rag.ingest import (
    CHROMA_DIR,
    COLLECTION_NAME
)


@lru_cache(maxsize=1)
def get_vector_store():

    if not (CHROMA_DIR / "chroma.sqlite3").exists():
        raise FileNotFoundError(
            "ChromaDB not found. Run document ingestion first."
        )

    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(CHROMA_DIR)
    )


def retrieve_documents(query: str, top_k: int = 3):

    query = query.strip()

    if not query:
        raise ValueError("Retrieval query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    vector_store = get_vector_store()

    results = vector_store.similarity_search_with_score(
        query=query,
        k=top_k
    )

    retrieved_documents = []

    for document, score in results:

        retrieved_documents.append({
            "content": document.page_content,
            "source": document.metadata.get(
                "source", "Unknown"
            ),
            "start_index": document.metadata.get(
                "start_index"
            ),
            "distance": float(score)
        })

    return retrieved_documents


def retrieve_context(query: str, top_k: int = 3):

    documents = retrieve_documents(
        query=query,
        top_k=top_k
    )

    return [
        document["content"]
        for document in documents
    ]


def test_retriever():

    query = (
        "What should a customer do after an "
        "unauthorized UPI transaction?"
    )

    print("Testing FraudShield RAG Retriever...\n")

    print(f"Query: {query}\n")

    documents = retrieve_documents(
        query=query,
        top_k=3
    )

    print(f"Retrieved Documents: {len(documents)}")

    for index, document in enumerate(
        documents, start=1
    ):

        print(f"\n{'=' * 50}")
        print(f"Result {index}")
        print(f"Source: {document['source']}")
        print(f"Distance: {document['distance']:.4f}")
        print(f"{'=' * 50}")

        print(document["content"])

    assert len(documents) == 3, (
        "Unexpected retrieval result count."
    )

    print("\nRAG retrieval completed successfully!")


if __name__ == "__main__":
    test_retriever()