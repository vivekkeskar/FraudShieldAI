from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_embeddings():

    embeddings = HuggingFaceEmbeddings(
        model_name=MODEL_NAME,
        model_kwargs={
            "device": "cpu"
        },
        encode_kwargs={
            "normalize_embeddings": True
        }
    )

    return embeddings


def test_embeddings():

    print("Loading HuggingFace embedding model...")
    print(f"Model: {MODEL_NAME}\n")

    embeddings = get_embeddings()

    sample_text = (
        "Customer reported an unauthorized UPI "
        "transaction of 5000 rupees."
    )

    vector = embeddings.embed_query(sample_text)

    print(f"Sample Text: {sample_text}")
    print(f"Vector Dimension: {len(vector)}")
    print(f"First 5 Values: {vector[:5]}")

    assert len(vector) == 384, "Unexpected vector dimension."

    print("\nEmbeddings generated successfully!")


if __name__ == "__main__":
    test_embeddings()
    