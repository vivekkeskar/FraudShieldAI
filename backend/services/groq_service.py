from groq import Groq
from backend.config import GROQ_API_KEY, validate_config

MODEL_NAME = "openai/gpt-oss-120b"


def get_groq_client():
    validate_config()
    return Groq(api_key=GROQ_API_KEY)


def generate_response(prompt):
    client = get_groq_client()

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a banking fraud assistance specialist. "
                    "Provide accurate, concise and safe guidance. "
                    "Never request OTPs, PINs or passwords."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_completion_tokens=1024
    )

    return response.choices[0].message.content


def test_groq_connection():
    prompt = (
        "A customer reports an unauthorized bank transaction. "
        "What immediate safety steps should they take?"
    )

    print(f"Model: {MODEL_NAME}")
    print("\nTesting FraudShield AI response...\n")

    response = generate_response(prompt)

    print(response)
    print("\nGroq LLM response generated successfully!")


if __name__ == "__main__":
    test_groq_connection()