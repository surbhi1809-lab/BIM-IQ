"""Conservative architectural applicability checks."""

def assess_applicability(source, context="Unspecified"):
    status = source.get("status", "Unknown")
    document = source.get("document_id", "")
    scope = source.get("scope", "Unspecified")

    if document == "DOR-001":
        scope = "New architectural doors"

    if status != "Active":
        result = "Excluded"
        reason = "Source is not an active revision."

    elif document == "DOR-001" and context == "Retained doors":
        result = "Out of scope"
        reason = (
            "The door manual covers new doors. "
            "Retained-door requirements need separate "
            "approved renovation or project guidance."
        )

    elif document == "DOR-001" and context == "New doors":
        result = "Scope matches"
        reason = (
            "Document scope matches new doors. "
            "Verify the individual clause before use."
        )

    else:
        result = "Reviewer verification required"
        reason = (
            "Document scope alone does not establish "
            "that this clause answers the question."
        )

    return {
        "document_id": document,
        "revision": source.get("revision", "Unknown"),
        "status": status,
        "scope": scope,
        "context": context,
        "applicability": result,
        "reason": reason
    }
