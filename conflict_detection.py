"""Limited explicit architectural conflict checks.

Not a general-purpose contradiction or compliance engine.
"""
import re
from applicability import assess_applicability


def detect_conflicts(sources, context="Unspecified"):
    if context != "New doors":
        return []

    requirements = []

    for source in sources:
        assessment = assess_applicability(source, context)

        if assessment["status"] != "Active":
            continue

        if assessment["applicability"] in (
            "Excluded", "Out of scope"
        ):
            continue

        if assessment["scope"] != "New architectural doors":
            continue

        text = " ".join(source.get("excerpt", "").split())

        match = re.fullmatch(
            r"New door tags must use prefix ([A-Z0-9-]+)\.",
            text,
            flags=re.IGNORECASE
        )

        if not match:
            continue

        requirements.append({
            "value": match.group(1).upper(),
            "source": dict(source)
        })

    conflicts = []

    for i, left in enumerate(requirements):
        for right in requirements[i+1:]:
            if left["value"] == right["value"]:
                continue

            conflicts.append({
                "status": "Potential conflict",
                "topic": "New door tag prefix",
                "recommended_outcome": "Ambiguous guidance",
                "reason": (
                    "Active requirements prescribe different "
                    "mandatory prefixes for new doors. "
                    "Reviewer resolution is required."
                ),
                "evidence": [left, right]
            })

    return conflicts
