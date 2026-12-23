
"""JSON Lines CLI: one request and one response per line."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, TextIO

from morphon.context import SharedContext
from morphon.primitives import Morphism, MorphonError


def _reject_json_constant(value: str) -> None:
    """Reject non-standard JSON numeric constants such as NaN and Infinity."""
    raise ValueError(f"invalid JSON numeric constant: {value}")


def _required_string(request: dict[str, Any], key: str) -> str:
    """Read a required, non-empty string from a request."""
    value = request[key]

    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")

    return value


def dispatch(
    request: dict[str, Any],
    contexts: dict[str, SharedContext],
) -> dict[str, Any]:
    """Dispatch one JSON request and return one JSON-compatible response."""
    operation = request.get("op")

    if operation == "create_context":
        context_id = _required_string(request, "context_id")
        observations = request["observations"]
        substrate = request.get("substrate", "agnostic")

        if not isinstance(observations, list):
            raise ValueError("observations must be a JSON array")

        if not isinstance(substrate, str):
            raise ValueError("substrate must be a string")

        if context_id in contexts:
            raise ValueError(f"context already exists: {context_id}")

        context = SharedContext(
            context_id,
            observations,
            substrate=substrate,
        )

        contexts[context_id] = context

        return {
            "ok": True,
            "context": context.to_dict()["context"],
        }

    if not isinstance(operation, str):
        raise ValueError("op must be a string")

    context_id = _required_string(request, "context_id")

    if context_id not in contexts:
        raise KeyError(f"unknown context: {context_id}")

    context = contexts[context_id]

    if operation == "perform":
        activity_id = _required_string(request, "activity_id")

        morphism_data = request["morphism"]
        if not isinstance(morphism_data, dict):
            raise ValueError("morphism must be a JSON object")

        state = request["state"]
        if not isinstance(state, list):
            raise ValueError("state must be a JSON array")

        attributes = request.get("attributes", {})
        if not isinstance(attributes, dict):
            raise ValueError("attributes must be a JSON object")

        activity = context.perform(
            activity_id,
            Morphism.from_dict(morphism_data),
            state,
            attributes=attributes,
        )

        return {
            "ok": True,
            "activity": activity.to_dict(),
        }

    if operation == "crystallize":
        concepts = context.crystallize()

        return {
            "ok": True,
            "crystallizations": [
                concept.to_dict()
                for concept in concepts
            ],
        }

    if operation == "relate":
        source_id = _required_string(request, "source_id")
        target_id = _required_string(request, "target_id")
        kind = _required_string(request, "kind")

        attributes = request.get("attributes", {})
        if not isinstance(attributes, dict):
            raise ValueError("attributes must be a JSON object")

        relation = context.relate(
            source_id,
            target_id,
            kind,
            attributes=attributes,
        )

        return {
            "ok": True,
            "relation": relation.to_dict(),
        }

    if operation == "query":
        crystallization_id = _required_string(
            request,
            "crystallization_id",
        )

        return {
            "ok": True,
            "result": context.query(crystallization_id),
        }

    if operation == "export":
        return {
            "ok": True,
            "result": context.to_dict(),
        }

    raise ValueError(f"unsupported operation: {operation!r}")


def serve(
    input_stream: TextIO = sys.stdin,
    output_stream: TextIO = sys.stdout,
) -> int:
    """Process JSON Lines requests until the input stream is exhausted."""
    contexts: dict[str, SharedContext] = {}

    for line_number, line in enumerate(input_stream, start=1):
        if not line.strip():
            continue

        try:
            request = json.loads(
                line,
                parse_constant=_reject_json_constant,
            )

            if not isinstance(request, dict):
                raise ValueError(
                    "each JSON Lines record must be an object"
                )

            response = dispatch(request, contexts)

        except (
            KeyError,
            TypeError,
            ValueError,
            ArithmeticError,
            MorphonError,
        ) as error:
            response = {
                "ok": False,
                "error": str(error),
                "line": line_number,
            }

        try:
            encoded = json.dumps(
                response,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            )
        except (TypeError, ValueError) as error:
            encoded = json.dumps(
                {
                    "ok": False,
                    "error": f"response serialization failed: {error}",
                    "line": line_number,
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            )

        output_stream.write(encoded + "\n")
        output_stream.flush()

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="morphon",
        description="Minimal transformation-first semantic kernel",
    )

    parser.add_argument(
        "command",
        nargs="?",
        choices=("serve",),
        default="serve",
    )

    parser.parse_args()

    return serve()


if __name__ == "__main__":
    raise SystemExit(main())
