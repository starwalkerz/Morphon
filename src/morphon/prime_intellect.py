
"""Optional Prime Intellect SFT data exporter.

This module converts populated Morphon contexts into JSON Lines records
using the messages format accepted by Prime-RL supervised fine-tuning.

It has no third-party runtime dependencies and is not imported by the
Morphon core.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, TextIO

from morphon.context import SharedContext


_SYSTEM_PROMPT = (
    "You are processing structured transformation activity records. "
    "Your task is to derive crystallizations using only the observation "
    "keys declared by the context. Group activities when their values "
    "for every declared observation key are identical. Do not split "
    "groups using unobserved fields. Preserve the observation key order "
    "when constructing each signature. Include every contributing "
    "activity identifier exactly once. Sort activity identifiers "
    "within each group. Return only valid JSON with one top-level "
    "field named 'crystallizations'. Each crystallization must contain "
    "'observations', 'signature', and 'activity_ids'. Do not invent "
    "concept identifiers, labels, or additional fields."
)


def _canonical_json(value: object) -> str:
    """Return a deterministic JSON representation."""
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def build_training_record(context: SharedContext) -> dict[str, object]:
    """Build one Prime-RL messages-format training record.

    The input contains the context declaration and all recorded activities.
    The target contains the crystallizations derived by Morphon.

    A context must contain at least one activity and one crystallization.
    """
    if not isinstance(context, SharedContext):
        raise TypeError("context must be a SharedContext")

    activities = context.activities
    crystallizations = context.crystallizations

    if not activities:
        raise ValueError(
            "cannot export a context without recorded activities"
        )

    if not crystallizations:
        raise ValueError(
            "cannot export a context without crystallizations; "
            "call context.crystallize() first"
        )

    context_payload = {
        "context_id": context.context_id,
        "observations": list(context.observations),
        "substrate": context.substrate,
    }

    activity_payload = [
        activity.to_dict()
        for activity in activities
    ]

    target_crystallizations = []

    for crystallization in crystallizations:
        data = crystallization.to_dict()

        target_crystallizations.append(
            {
                "observations": data["observations"],
                "signature": data["signature"],
                "activity_ids": data["activity_ids"],
            }
        )

    # Match the deterministic signature ordering used by Morphon's
    # crystallization operation.
    target_crystallizations.sort(
        key=lambda item: _canonical_json(item["signature"])
    )

    input_payload = {
        "context": context_payload,
        "activities": activity_payload,
    }

    target_payload = {
        "crystallizations": target_crystallizations,
    }

    messages = [
        {
            "role": "system",
            "content": _SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": _canonical_json(input_payload),
        },
        {
            "role": "assistant",
            "content": _canonical_json(target_payload),
        },
    ]

    return {"messages": messages}


def _write_records(
    contexts: Iterable[SharedContext],
    stream: TextIO,
) -> int:
    """Write training records and return the number of records written."""
    count = 0

    for context in contexts:
        record = build_training_record(context)

        stream.write(_canonical_json(record))
        stream.write("\n")

        count += 1

    return count


def write_training_jsonl(
    contexts: Iterable[SharedContext],
    destination: str | Path | TextIO,
) -> int:
    """Export contexts as Prime-RL messages-format JSON Lines.

    Args:
        contexts:
            An iterable of populated SharedContext instances.
        destination:
            A filesystem path or an already-open text stream.

    Returns:
        The number of training records written.

    The caller owns the lifecycle of a supplied text stream.
    Filesystem destinations are opened in UTF-8 write mode.
    """
    if isinstance(destination, (str, Path)):
        path = Path(destination)

        with path.open(
            "w",
            encoding="utf-8",
            newline="\n",
        ) as stream:
            return _write_records(contexts, stream)

    return _write_records(contexts, destination)
    