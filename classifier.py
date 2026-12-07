
import re


BCA_PATTERN = re.compile(
    r"\bB\s*\.?\s*C\s*\.?\s*A\s*\.?\b",
    re.IGNORECASE
)

GENERAL_EXAM_PATTERN = re.compile(
    r"\ball (?:the )?examinations?\b",
    re.IGNORECASE
)

REVIEW_KEYWORDS = [
    "mgu-ugp",
    "undergraduate",
    "all ug programmes",
    "all undergraduate programmes",
    "common course",
]

THREE_YEAR_PATTERN = re.compile(
    r"\b(?:three|3)[ -]year\b|\b3\s*years?\b",
    re.IGNORECASE
)

FOUR_YEAR_PATTERN = re.compile(
    r"\b(?:four|4)[ -]year\b|\b4\s*years?\b",
    re.IGNORECASE
)

def get_exam_type(notification):
    title = notification.get("title", "").lower()

    if re.search(r"\bpractical\b", title):
        return "practical"

    if re.search(r"\btheory\b", title):
        return "theory"

    administrative_terms = (
        "fee notification",
        "internship fee",
        "revaluation",
        "e-copy",
    )

    if any(term in title for term in administrative_terms):
        return "general"

    archive_type = notification.get("archive_type", "").lower()

    if archive_type in ("theory", "practical", "general"):
        return archive_type

    return "unknown"

def get_course_duration(combined_text):
    text = combined_text.lower()

    has_three_year = bool(THREE_YEAR_PATTERN.search(text))
    has_four_year = bool(FOUR_YEAR_PATTERN.search(text))

    # Explicitly covers both programme durations.
    if has_three_year and has_four_year:
        return "common"

    # Newer four-year Honours pathway.
    if re.search(
        r"\bmgu\s*[-–]?\s*bca\b.*?\(\s*(?:honours?|hons?\.?)\s*\)",
        text,
        re.I,
    ):
        return "4_year"

    if has_four_year:
        return "4_year"

    # Explicit three-year programme.
    if has_three_year:
        return "3_year"

    # Older BCA curriculum under the CBCSS scheme.
    has_bca = bool(BCA_PATTERN.search(text))
    has_cbcs = bool(
        re.search(r"\bc\.?\s*b\.?\s*c\.?\s*s\.?\s*s?\.?\b", text, re.I)
    )

    if has_bca and has_cbcs:
        return "3_year"

    return "unknown"


def classify_notification(notification, pdf_text=""):
    main_text = re.split(
        r"\bcopy\s+to\s*:",
        pdf_text,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    combined_text = (
        notification.get("reference", "") + " " +
        notification.get("title", "") + " " +
        main_text
    )

    lowered_text = combined_text.lower()

    if BCA_PATTERN.search(combined_text):
        classification = "direct_bca"

    elif GENERAL_EXAM_PATTERN.search(combined_text):
        classification = "general_exam"

    elif any(
        keyword in lowered_text
        for keyword in REVIEW_KEYWORDS
    ):
        classification = "review"

    else:
        classification = "unrelated"

    return {
        "classification": classification,
        "exam_type": get_exam_type(notification),
        "course_duration": get_course_duration(combined_text),
    }
