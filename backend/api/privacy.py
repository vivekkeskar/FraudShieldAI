import re


SENSITIVE_PATTERNS = {

    "OTP": (
        r"\b(?:otp|one[- ]time password)"
        r"\s*(?:number|code)?\s*(?:is|was|=|:)?"
        r"\s*\d{4,8}\b"
    ),

    "PIN": (
        r"\b(?:(?:upi|atm|card)\s+)?pin"
        r"\s*(?:number)?\s*(?:is|was|=|:)?"
        r"\s*\d{4,6}\b"
    ),

    "CVV": (
        r"\bcvv\s*(?:number|code)?"
        r"\s*(?:is|was|=|:)?\s*\d{3,4}\b"
    ),

    "PASSWORD": (
        r"\bpassword\s*(?:is|was|=|:)"
        r"\s*[^\s,;]+"
    ),

    "ACCOUNT": (
        r"\b(?:bank\s+)?account\s*"
        r"(?:number|no\.?)?\s*(?:is|was|=|:)?"
        r"\s*\d(?:[ -]?\d){8,17}\b"
    ),

    "AADHAAR": (
        r"\b(?:aadhaar|aadhar)"
        r"\s*(?:number)?\s*(?:is|was|=|:)?"
        r"\s*\d{4}[ -]?\d{4}[ -]?\d{4}\b"
    ),

    "PAN": (
        r"\b[A-Z]{5}\d{4}[A-Z]\b"
    ),

    "CARD": (
        r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)"
    ),

    "EMAIL": (
        r"\b[A-Za-z0-9._%+-]+"
        r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),

    "PHONE": (
        r"(?<!\d)(?:\+91[ -]?)?"
        r"[6-9]\d{4}[ -]?\d{5}(?!\d)"
    )
}


def sanitize_text(text: str) -> str:

    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    sanitized_text = text

    for category, pattern in SENSITIVE_PATTERNS.items():

        sanitized_text = re.sub(
            pattern,
            f"[REDACTED_{category}]",
            sanitized_text,
            flags=re.IGNORECASE
        )

    return sanitized_text


def detect_sensitive_information(text: str) -> list[str]:

    detected_categories = []

    for category, pattern in SENSITIVE_PATTERNS.items():

        if re.search(pattern, text, flags=re.IGNORECASE):

            detected_categories.append(category)

    return detected_categories


def sanitize_transcript(transcript: str) -> dict:

    detected_categories = detect_sensitive_information(
        transcript
    )

    sanitized = sanitize_text(transcript)

    return {
        "sanitized_transcript": sanitized,
        "sensitive_information_detected": bool(
            detected_categories
        ),
        "detected_categories": detected_categories
    }


def test_privacy_filter():

    print("Testing FraudShield Privacy Filter...\n")

    test_cases = [

        ("My OTP is 123456", "OTP"),

        ("My UPI PIN is 1234", "PIN"),

        ("My CVV is 123", "CVV"),

        ("My password is DemoPass123!", "PASSWORD"),

        ("My card number is 4111 1111 1111 1111", "CARD"),

        ("My account number is 123456789012", "ACCOUNT"),

        ("My Aadhaar number is 1234 5678 9012", "AADHAAR"),

        ("My PAN is ABCDE1234F", "PAN"),

        ("My email is demo@example.com", "EMAIL"),

        ("My phone number is 9876543210", "PHONE")

    ]

    for text, category in test_cases:

        sanitized = sanitize_text(text)

        assert f"[REDACTED_{category}]" in sanitized

        print(f"{category} redaction: PASS")

    safe_transcript = (
        "Customer reported an unauthorized UPI "
        "transaction of 5000 rupees ten minutes ago."
    )

    assert sanitize_text(safe_transcript) == safe_transcript

    print("\nTransaction amount preservation: PASS")

    assert sanitize_text("Call cybercrime helpline 1930") == (
        "Call cybercrime helpline 1930"
    )

    print("Emergency helpline preservation: PASS")

    sample_transcript = (
        "Customer: I lost 5000 rupees in UPI fraud. "
        "My OTP is 123456 and my UPI PIN is 1234. "
        "My email is demo@example.com."
    )

    result = sanitize_transcript(sample_transcript)

    assert result["sensitive_information_detected"]

    assert "123456" not in result["sanitized_transcript"]

    assert "demo@example.com" not in result["sanitized_transcript"]

    print("\nSanitized Transcript:")

    print(result["sanitized_transcript"])

    print("\nDetected Categories:")

    print(result["detected_categories"])

    print("\nPrivacy Filter testing completed successfully!")


if __name__ == "__main__":

    test_privacy_filter()