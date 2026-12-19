"""Screen readiness for the two pinned, empty-contact, en-US fixtures."""

CONTACT = "com.google.android.contacts"
EXPENSE = "com.arduia.expense"


def home_ready(pkg, root):
    nodes = [e for e in root.iter("node") if e.get("package") == pkg]
    labels = {e.get("text") for e in nodes}
    if pkg == CONTACT:
        return ({"Search contacts", "No contacts yet", "Highlights"} <= labels
                and any(e.get("content-desc") == "Create contact" for e in nodes))
    return pkg == EXPENSE and "Home" in labels
