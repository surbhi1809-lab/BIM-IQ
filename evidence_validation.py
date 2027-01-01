"""Reviewer decision safeguards for architectural evidence."""

EVIDENCE_ROLES = (
    "Direct requirement",
    "Corroborating evidence",
    "Supporting context",
    "Conflicting requirement",
    "Related but not applicable"
)

DECISION_OUTCOMES = (
    "Existing rule",
    "Ambiguous guidance",
    "Insufficient evidence",
    "Suspected gap"
)


def evidence_identity(source):
    return (
        source["document_id"],
        source["revision"],
        source["page"],
        source["clause"],
        source["excerpt"]
    )


def validate_evidence_decision(
    outcome, refs, conflicts=None,
    other_guidance_checked=""
):
    conflicts = conflicts or []

    if outcome not in DECISION_OUTCOMES:
        raise ValueError(
            "Explicitly select a reviewer decision."
        )

    for ref in refs:
        role = ref.get("evidence_role")

        if role not in EVIDENCE_ROLES:
            raise ValueError(
                "Assign an evidence role to every checked passage."
            )

        blocked = (
            ref.get("status") != "Active"
            or ref.get("applicability") in (
                "Excluded", "Out of scope"
            )
        )

        if blocked and role != "Related but not applicable":
            raise ValueError(
                "Excluded or out-of-scope evidence must be "
                "recorded as related but not applicable."
            )

    if conflicts:
        if outcome in ("Existing rule", "Suspected gap"):
            raise ValueError(
                "An unresolved potential conflict prevents "
                "this decision."
            )

        if outcome == "Ambiguous guidance":
            required = {
                evidence_identity(item["source"])
                for conflict in conflicts
                for item in conflict["evidence"]
            }

            checked = {
                evidence_identity(ref)
                for ref in refs
                if ref.get("evidence_role")
                == "Conflicting requirement"
            }

            if not required.issubset(checked):
                raise ValueError(
                    "Check and identify all conflicting "
                    "requirements before saving."
                )

    if outcome == "Existing rule":
        direct = [
            ref for ref in refs
            if ref.get("evidence_role") == "Direct requirement"
            and ref.get("status") == "Active"
            and ref.get("applicability") in (
                "Scope matches",
                "Reviewer verification required"
            )
        ]

        if not direct:
            raise ValueError(
                "An existing rule requires at least one "
                "checked, potentially applicable direct requirement."
            )

    if outcome == "Suspected gap":
        guidance = other_guidance_checked.strip()

        if not guidance or guidance.lower() in (
            "none", "not checked", "n/a",
            "na", "unknown", "no"
        ):
            raise ValueError(
                "Record what additional project or firm "
                "guidance was checked before proposing a gap."
            )

    return True
