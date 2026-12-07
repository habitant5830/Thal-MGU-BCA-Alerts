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

    if BCA_PATTERN.search(combined_text):
        return "direct_bca"

    if GENERAL_EXAM_PATTERN.search(combined_text):
        return "general_exam"

    lowered_text = combined_text.lower()

    if any(keyword in lowered_text for keyword in REVIEW_KEYWORDS):
        return "review"

    return "unrelated"