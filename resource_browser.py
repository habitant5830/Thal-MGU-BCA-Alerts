
import json
from pathlib import Path
from itertools import count

PROJECT_DIR = Path(__file__).resolve().parent
CATALOGUE_FILE = PROJECT_DIR / "resources.json"
NAVIGATION_STATES = {}
NAVIGATION_COUNTER = count(1)


def register_navigation(state):
    """Register a navigation action and return its short callback ID."""

    token = str(next(NAVIGATION_COUNTER))
    NAVIGATION_STATES[token] = state

    return token


def get_navigation_state(token):
    """Retrieve a previously registered navigation action."""

    return NAVIGATION_STATES.get(token)

def load_resources():
    """Load the resource catalogue without modifying it."""

    if not CATALOGUE_FILE.exists():
        raise FileNotFoundError(
            f"Resource catalogue not found: {CATALOGUE_FILE}"
        )

    with CATALOGUE_FILE.open("r", encoding="utf-8") as file:
        resources = json.load(file)

    if not isinstance(resources, list):
        raise ValueError("Invalid resource catalogue format.")

    return resources


def get_semesters(resources):
    """Return available semesters in numerical order."""

    semesters = {
        item["semester"]
        for item in resources
        if item.get("semester")
    }

    return sorted(semesters, key=lambda value: int(value))


def get_subjects(resources, semester):
    """Return subjects belonging to a semester."""

    semester = int(semester)

    subjects = {
        item["subject"]
        for item in resources
        if item.get("semester") == semester
        and item.get("subject")
    }

    return sorted(subjects)


def get_folder_contents(resources, semester, subject, folder=""):
    """Return immediate folders and files inside a subject folder."""

    prefix = f"semester-{semester}/{subject}/"

    if folder:
        prefix += folder.strip("/") + "/"

    folders = set()
    files = []

    for item in resources:
        path = item["path"]

        if not path.startswith(prefix):
            continue

        remaining = path[len(prefix):]

        if "/" in remaining:
            folder_name = remaining.split("/", 1)[0]
            folders.add(folder_name)
        else:
            files.append(item)

    return {
        "folders": sorted(folders, key=str.lower),
        "files": sorted(files, key=lambda item: item["name"].lower())
    }


def paginate_contents(contents, page=0, page_size=8):
    """Combine folders and files into a paginated list."""

    if page_size < 1:
        raise ValueError("Page size must be at least 1.")

    items = []

    for folder in contents["folders"]:
        items.append({
            "kind": "folder",
            "name": folder
        })

    for file in contents["files"]:
        items.append({
            "kind": "file",
            "name": file["name"],
            "resource": file
        })

    total_items = len(items)
    total_pages = max(1, (total_items + page_size - 1) // page_size)

    page = max(0, min(int(page), total_pages - 1))

    start = page * page_size

    return {
        "items": items[start:start + page_size],
        "page": page,
        "total_pages": total_pages,
        "total_items": total_items
    }



def build_resource_menu(
    resources,
    semester,
    subject,
    folder="",
    page=0,
    back_data="menu:resources"
):
    """Build a navigable Telegram menu for folders and files."""

    contents = get_folder_contents(
        resources,
        semester,
        subject,
        folder
    )

    paginated = paginate_contents(contents, page)

    title = folder.split("/")[-1] if folder else subject
    keyboard = []

    for item in paginated["items"]:

        if item["kind"] == "folder":

            next_folder = (
                f"{folder}/{item['name']}"
                if folder else item["name"]
            )

            token = register_navigation({
                "action": "folder",
                "semester": semester,
                "subject": subject,
                "folder": next_folder,
                "parent_folder": folder,
                "page": 0
            })

            keyboard.append([{
                "text": f"📁 {item['name']}",
                "callback_data": f"res:open:{token}"
            }])

        else:
            resource = item["resource"]

            keyboard.append([{
                "text": f"📄 {item['name']}",
                "url": resource["mega_url"]
            }])

    navigation = []

    if paginated["page"] > 0:

        token = register_navigation({
            "action": "page",
            "semester": semester,
            "subject": subject,
            "folder": folder,
            "parent_folder": folder.rpartition("/")[0] if folder else "",
            "page": paginated["page"] - 1
        })

        navigation.append({
            "text": "⬅️ Previous",
            "callback_data": f"res:open:{token}"
        })

    if paginated["page"] < paginated["total_pages"] - 1:

        token = register_navigation({
            "action": "page",
            "semester": semester,
            "subject": subject,
            "folder": folder,
            "parent_folder": folder.rpartition("/")[0] if folder else "",
            "page": paginated["page"] + 1
        })

        navigation.append({
            "text": "Next ➡️",
            "callback_data": f"res:open:{token}"
        })

    if navigation:
        keyboard.append(navigation)

    
    if folder:
        parent_folder = folder.rpartition("/")[0]

        back_token = register_navigation({
            "action": "folder",
            "semester": semester,
            "subject": subject,
            "folder": parent_folder,
            "page": 0
        })

        back_data = f"res:open:{back_token}"

    else:
        back_token = register_navigation({
            "action": "subjects",
            "semester": semester
        })

        back_data = f"res:open:{back_token}"

    keyboard.append([
        {
            "text": "🔙 Back",
            "callback_data": back_data
        },
        {
            "text": "🏠 Home",
            "callback_data": "menu:home"
        }
    ])

    return {
        "text": (
            f"<b>{title}</b>\n\n"
            f"Items: {paginated['total_items']}\n"
            f"Page: {paginated['page'] + 1}/"
            f"{paginated['total_pages']}"
        ),
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }



def build_semester_menu(resources):
    """Build the semester selection menu."""

    keyboard = []

    for semester in get_semesters(resources):
        token = register_navigation({
            "action": "semester",
            "semester": semester
        })

        keyboard.append([{
            "text": f"📘 Semester {semester}",
            "callback_data": f"res:open:{token}"
        }])

    # Previous Question Papers
    token = register_navigation({
        "action": "question_papers",
        "folder": "",
        "page": 0
    })

    keyboard.append([{
        "text": "📝 Previous Question Papers",
        "callback_data": f"res:open:{token}"
    }])

    keyboard.append([{
        "text": "📚 Syllabus",
        "callback_data": "menu:syllabus"
    }])

    # BCA Curriculum
    curriculum = next(
        (
            item for item in resources
            if item.get("category") == "curriculum"
        ),
        None
    )

    if curriculum and curriculum.get("mega_url"):
        keyboard.append([{
            "text": "📘 BCA Curriculum",
            "url": curriculum["mega_url"]
        }])

    keyboard.append([{
        "text": "🏠 Home",
        "callback_data": "menu:home"
    }])

    return {
        "text": "<b>📚 BCA Resources</b>\n\nChoose your semester:",
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }


def build_subject_menu(resources, semester, back_data="menu:resources"):
    """Build the subject selection menu for a semester."""

    keyboard = []

    for subject in get_subjects(resources, semester):
        token = register_navigation({
            "action": "subject",
            "semester": semester,
            "subject": subject
        })

        keyboard.append([{
            "text": f"📂 {subject}",
            "callback_data": f"res:open:{token}"
        }])

    keyboard.append([
        {
            "text": "🔙 Back",
            "callback_data": back_data
        },
        {
            "text": "🏠 Home",
            "callback_data": "menu:home"
        }
    ])

    return {
        "text": (
            f"<b>📘 Semester {semester}</b>\n\n"
            "Choose a subject:"
        ),
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }


def build_question_paper_menu(resources, folder="", page=0):
    """Build the previous question papers navigation menu."""

    prefix = "previous-qn-papers"

    if folder:
        prefix = f"{prefix}/{folder}"

    folders = set()
    files = []

    for resource in resources:
        path = resource["path"]

        if not path.startswith(prefix + "/"):
            continue

        relative = path[len(prefix) + 1:]
        parts = relative.split("/")

        if len(parts) > 1:
            folders.add(parts[0])
        else:
            files.append(resource)

    contents = {
        "folders": sorted(folders),
        "files": sorted(files, key=lambda x: x["name"].lower())
    }

    paginated = paginate_contents(contents, page, page_size=8)

    keyboard = []

    for item in paginated["items"]:

        if item["kind"] == "folder":
            next_folder = (
                f"{folder}/{item['name']}"
                if folder else item["name"]
            )

            token = register_navigation({
                "action": "question_papers",
                "folder": next_folder,
                "page": 0
            })

            keyboard.append([{
                "text": f"📁 {item['name']}",
                "callback_data": f"res:open:{token}"
            }])

        else:
            resource = item["resource"]

            keyboard.append([{
                "text": f"📄 {item['name']}",
                "url": resource["mega_url"]
            }])

    navigation = []

    if paginated["page"] > 0:
        token = register_navigation({
            "action": "question_papers",
            "folder": folder,
            "page": paginated["page"] - 1
        })

        navigation.append({
            "text": "⬅️ Previous",
            "callback_data": f"res:open:{token}"
        })

    if paginated["page"] < paginated["total_pages"] - 1:
        token = register_navigation({
            "action": "question_papers",
            "folder": folder,
            "page": paginated["page"] + 1
        })

        navigation.append({
            "text": "Next ➡️",
            "callback_data": f"res:open:{token}"
        })

    if navigation:
        keyboard.append(navigation)

    if folder:
        parent = folder.rpartition("/")[0]

        token = register_navigation({
            "action": "question_papers",
            "folder": parent,
            "page": 0
        })

        back_data = f"res:open:{token}"
    else:
        back_data = "menu:resources"

    keyboard.append([
        {
            "text": "🔙 Back",
            "callback_data": back_data
        },
        {
            "text": "🏠 Home",
            "callback_data": "menu:home"
        }
    ])

    title = folder.split("/")[-1] if folder else "Previous Question Papers"

    return {
        "text": (
            f"<b>📚 {title}</b>\n\n"
            f"Items: {paginated['total_items']}\n"
            f"Page: {paginated['page'] + 1}/"
            f"{paginated['total_pages']}"
        ),
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }


def build_syllabus_menu(resources):
    """Build a semester-wise syllabus menu."""

    keyboard = []

    syllabus_resources = sorted(
        [
            item for item in resources
            if item.get("category") == "syllabus"
            and item.get("mega_url")
        ],
        key=lambda item: item["semester"]
    )

    for item in syllabus_resources:
        keyboard.append([{
            "text": f"📘 Semester {item['semester']} — Syllabus",
            "url": item["mega_url"]
        }])

    keyboard.append([{
        "text": "🔙 Back",
        "callback_data": "menu:resources"
    }])

    keyboard.append([{
        "text": "🏠 Home",
        "callback_data": "menu:home"
    }])

    return {
        "text": (
            "<b>📚 BCA Syllabus</b>\n\n"
            "Choose your semester:"
        ),
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }
