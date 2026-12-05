import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

RETELL_API_KEY = os.getenv("RETELL_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")


def validate_config():
    required_keys = {
        "RETELL_API_KEY": RETELL_API_KEY,
        "GROQ_API_KEY": GROQ_API_KEY,
    }

    missing_keys = [
        name for name, value in required_keys.items()
        if not value or not value.strip()
        or value.startswith("your_")
    ]

    if missing_keys:
        raise RuntimeError(
            f"Missing configuration: {', '.join(missing_keys)}"
        )


if __name__ == "__main__":
    validate_config()

    print("Retell AI API key loaded successfully!")
    print("Groq API key loaded successfully!")
    print("FraudShield configuration is ready!")
