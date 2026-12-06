import os
from functools import lru_cache

from langchain_core.embeddings import Embeddings


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384


class ONNXHuggingFaceEmbeddings(Embeddings):

    def __init__(self):

        from chromadb.utils.embedding_functions import (
            ONNXMiniLM_L6_V2
        )

        self.model = ONNXMiniLM_L6_V2(
            preferred_providers=["CPUExecutionProvider"]
        )

    def embed_documents(
        self, texts: list[str]
    ) -> list[list[float]]:

        if not texts:
            return []

        vectors = self.model(texts)

        return [
            [float(value) for value in vector]
            for vector in vectors
        ]

    def embed_query(
        self, text: str
    ) -> list[float]:

        return self.embed_documents([text])[0]


@lru_cache(maxsize=1)
def get_embeddings() -> Embeddings:

    backend = os.getenv(
        "EMBEDDING_BACKEND", "onnx"
    ).strip().lower()

    if backend == "onnx":
        return ONNXHuggingFaceEmbeddings()

    if backend == "torch":

        from langchain_huggingface import (
            HuggingFaceEmbeddings
        )

        return HuggingFaceEmbeddings(
            model_name=MODEL_NAME,
            model_kwargs={
                "device": "cpu"
            },
            encode_kwargs={
                "normalize_embeddings": True
            }
        )

    raise ValueError(
        f"Unsupported embedding backend: {backend}"
    )


def test_embeddings():

    embeddings = get_embeddings()

    sample_text = (
        "Customer reported an unauthorized UPI "
        "transaction of 5000 rupees."
    )

    vector = embeddings.embed_query(sample_text)

    assert len(vector) == EMBEDDING_DIMENSION

    print("Model:", MODEL_NAME)
    print("Backend:", type(embeddings).__name__)
    print("Vector Dimension:", len(vector))
    print("First 5 Values:", vector[:5])
    print("Embedding test: PASSED")


if __name__ == "__main__":
    test_embeddings()
