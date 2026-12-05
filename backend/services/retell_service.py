from retell import Retell
from backend.config import RETELL_API_KEY, validate_config


def get_retell_client():
    validate_config()
    return Retell(api_key=RETELL_API_KEY)


def test_retell_connection():
    client = get_retell_client()

    try:
        client.agent.list()

        print("Retell AI connected successfully!")
        print("Retell API authentication verified!")

    except Exception as error:
        print(f"Retell AI connection failed: {error}")
        raise


if __name__ == "__main__":
    test_retell_connection()