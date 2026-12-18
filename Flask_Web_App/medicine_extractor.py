
import re


def extract_medicine_details(text):

    text = text.strip()

    details = {
        "Medicine Name": "Not detected",
        "Strength": "Not detected",
        "Frequency": "Not detected",
        "Duration": "Not detected",
        "Medicine Form": "Not detected"
    }

    # 1. Detect Strength
    strength_pattern = (
        r'\b\d+(?:\.\d+)?\s*(?:mg|ml|mcg|g|iu|%)\b'
    )

    strength = re.search(
        strength_pattern, text, re.IGNORECASE
    )

    if strength:
        details["Strength"] = strength.group().strip()

    # 2. Detect Frequency
    frequency_patterns = [
        r'\b(?:once|twice|thrice)\s+(?:daily|a day)\b',
        r'\b\d+\s*(?:times|x)\s*(?:daily|a day)\b',
        r'\b(?:OD|BD|BID|TDS|TID|QID)\b',
        r'\b\d+\s*-\s*\d+\s*-\s*\d+\b'
    ]

    frequency_pattern = None

    for pattern in frequency_patterns:

        frequency = re.search(
            pattern, text, re.IGNORECASE
        )

        if frequency:
            details["Frequency"] = frequency.group().strip()
            frequency_pattern = pattern
            break

    # 3. Detect Duration
    duration_pattern = (
        r'\b\d+\s*(?:days?|weeks?|months?)\b'
    )

    duration = re.search(
        duration_pattern, text, re.IGNORECASE
    )

    if duration:
        details["Duration"] = duration.group().strip()

    # 4. Detect Medicine Form
    medicine_forms = [
        "Tablet", "Capsule", "Syrup",
        "Injection", "Drops", "Cream",
        "Ointment", "Gel", "Solution",
        "Suspension", "Powder"
    ]

    detected_form = None

    for form in medicine_forms:

        match = re.search(
            r'\b' + re.escape(form) + r'\b',
            text,
            re.IGNORECASE
        )

        if match:
            details["Medicine Form"] = form
            detected_form = form
            break

    # 5. Extract Medicine Name
    medicine_name = text

    # Remove strength
    medicine_name = re.sub(
        strength_pattern,
        "",
        medicine_name,
        flags=re.IGNORECASE
    )

    # Remove frequency
    if frequency_pattern:
        medicine_name = re.sub(
            frequency_pattern,
            "",
            medicine_name,
            count=1,
            flags=re.IGNORECASE
        )

    # Remove duration and the word "for"
    medicine_name = re.sub(
        r'\bfor\s+\d+\s*(?:days?|weeks?|months?)\b',
        '',
        medicine_name,
        flags=re.IGNORECASE
    )

    # Remove any remaining duration
    medicine_name = re.sub(
        duration_pattern,
        "",
        medicine_name,
        flags=re.IGNORECASE
    )

    # Remove medicine form
    if detected_form:
        medicine_name = re.sub(
            r'\b' + re.escape(detected_form) + r'\b',
            "",
            medicine_name,
            count=1,
            flags=re.IGNORECASE
        )

    # Clean extra spaces and punctuation
    medicine_name = re.sub(
        r'\s+', ' ', medicine_name
    )

    medicine_name = medicine_name.strip(" ,.-")

    if medicine_name:
        details["Medicine Name"] = medicine_name

    return details
