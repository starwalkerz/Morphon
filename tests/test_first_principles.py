
"""First-principles tests for the transformation-first Morphon kernel.

Uses only the Python standard library.
"""

from __future__ import annotations

import io
import json
import unittest

from morphon.cli import serve
from morphon.context import SharedContext
from morphon.primitives import (
    Activity,
    DimensionError,
    Morphism,
    MorphonError,
    ObservationError,
)


def identity(name: str = "identity", dimension: int = 2) -> Morphism:
    """Construct an identity morphism."""
    matrix = tuple(
        tuple(
            1.0 if row == column else 0.0
            for column in range(dimension)
        )
        for row in range(dimension)
    )

    return Morphism(
        name,
        matrix,
        tuple(0.0 for _ in range(dimension)),
    )


def translation(
    name: str,
    offset: tuple[float, ...],
) -> Morphism:
    """Construct a translation morphism."""
    dimension = len(offset)

    matrix = tuple(
        tuple(
            1.0 if row == column else 0.0
            for column in range(dimension)
        )
        for row in range(dimension)
    )

    return Morphism(name, matrix, offset)


class FirstPrinciplesTests(unittest.TestCase):

    def test_context_requires_observation_regime(self) -> None:
        with self.assertRaises(MorphonError):
            SharedContext("empty", [])

    def test_context_rejects_duplicate_observations(self) -> None:
        with self.assertRaises(MorphonError):
            SharedContext(
                "duplicate",
                ["morphism_name", "morphism_name"],
            )

    def test_context_rejects_unsupported_observations(self) -> None:
        with self.assertRaises(MorphonError):
            SharedContext(
                "unsupported",
                ["unknown_dimension"],
            )

    def test_context_accepts_named_attribute_observations(self) -> None:
        context = SharedContext(
            "attributes",
            ["morphism_name", "attribute:tool"],
        )

        self.assertEqual(
            context.observations,
            ("morphism_name", "attribute:tool"),
        )

    def test_perform_records_transformation_activity(self) -> None:
        context = SharedContext(
            "workshop",
            ["morphism_name"],
        )

        morphism = translation("cut", (1.0, 2.0))

        activity = context.perform(
            "activity-001",
            morphism,
            (3.0, 4.0),
            attributes={"tool": "saw"},
        )

        self.assertIsInstance(activity, Activity)
        self.assertEqual(activity.id, "activity-001")
        self.assertEqual(activity.input_state, (3.0, 4.0))
        self.assertEqual(activity.output_state, (4.0, 6.0))
        self.assertEqual(activity.attributes["tool"], "saw")
        self.assertEqual(len(context.activities), 1)

    def test_perform_preserves_activity_identity(self) -> None:
        context = SharedContext(
            "identity",
            ["morphism_name"],
        )

        morphism = identity()

        first = context.perform(
            "activity-001",
            morphism,
            (1.0, 2.0),
        )

        second = context.perform(
            "activity-001",
            morphism,
            (1.0, 2.0),
        )

        self.assertEqual(first, second)
        self.assertEqual(len(context.activities), 1)

    def test_activity_identifier_collision_is_rejected(self) -> None:
        context = SharedContext(
            "collision",
            ["morphism_name"],
        )

        context.perform(
            "activity-001",
            identity(),
            (1.0, 2.0),
        )

        with self.assertRaises(MorphonError):
            context.perform(
                "activity-001",
                translation("different", (1.0, 1.0)),
                (1.0, 2.0),
            )

    def test_crystallization_is_derived_from_activities(self) -> None:
        context = SharedContext(
            "crystallization",
            ["morphism_name"],
        )

        self.assertEqual(context.crystallizations, ())

        context.perform(
            "activity-001",
            identity("cut"),
            (1.0, 2.0),
        )

        concepts = context.crystallize()

        self.assertEqual(len(concepts), 1)
        self.assertEqual(concepts[0].label, "cut")
        self.assertEqual(
            concepts[0].activity_ids,
            ("activity-001",),
        )

    def test_unobserved_attributes_do_not_distinguish_activities(self) -> None:
        context = SharedContext(
            "unobserved",
            ["morphism_name"],
        )

        morphism = identity("cut")

        context.perform(
            "activity-001",
            morphism,
            (1.0, 2.0),
            attributes={"tool": "saw"},
        )

        context.perform(
            "activity-002",
            morphism,
            (8.0, 9.0),
            attributes={"tool": "axe"},
        )

        concepts = context.crystallize()

        self.assertEqual(len(concepts), 1)
        self.assertEqual(
            concepts[0].activity_ids,
            ("activity-001", "activity-002"),
        )

    def test_observed_attributes_distinguish_activities(self) -> None:
        context = SharedContext(
            "observed",
            ["morphism_name", "attribute:tool"],
        )

        morphism = identity("cut")

        context.perform(
            "activity-001",
            morphism,
            (1.0, 2.0),
            attributes={"tool": "saw"},
        )

        context.perform(
            "activity-002",
            morphism,
            (8.0, 9.0),
            attributes={"tool": "axe"},
        )

        concepts = context.crystallize()

        self.assertEqual(len(concepts), 2)

    def test_different_observation_regimes_produce_different_concepts(self) -> None:
        activities = [
            Activity.perform(
                "activity-001",
                identity("cut"),
                (1.0, 2.0),
            ),
            Activity.perform(
                "activity-002",
                identity("cut"),
                (8.0, 9.0),
            ),
        ]

        names_only = SharedContext(
            "names-only",
            ["morphism_name"],
        )

        states_observed = SharedContext(
            "states-observed",
            ["morphism_name", "input_state"],
        )

        for activity in activities:
            names_only.add_activity(activity)
            states_observed.add_activity(activity)

        first = names_only.crystallize()
        second = states_observed.crystallize()

        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 2)

        self.assertNotEqual(
            {concept.id for concept in first},
            {concept.id for concept in second},
        )

    def test_crystallization_is_deterministic(self) -> None:
        context = SharedContext(
            "deterministic",
            ["morphism_name"],
        )

        context.perform(
            "activity-002",
            identity("cut"),
            (2.0, 3.0),
        )

        context.perform(
            "activity-001",
            identity("cut"),
            (5.0, 6.0),
        )

        first = context.crystallize()
        second = context.crystallize()

        self.assertEqual(first, second)
        self.assertEqual(
            context.crystallizations,
            first,
        )

    def test_crystallization_preserves_context_identity(self) -> None:
        context = SharedContext(
            "context-identity",
            ["morphism_name"],
        )

        context.perform(
            "activity-001",
            identity("cut"),
            (1.0, 2.0),
        )

        concept = context.crystallize()[0]

        self.assertEqual(
            concept.context_id,
            "context-identity",
        )

    def test_relations_connect_crystallizations(self) -> None:
        context = SharedContext(
            "relations",
            ["morphism_name"],
        )

        context.perform(
            "activity-001",
            identity("cut"),
            (1.0, 2.0),
        )

        context.perform(
            "activity-002",
            identity("join"),
            (3.0, 4.0),
        )

        concepts = context.crystallize()

        self.assertEqual(len(concepts), 2)

        relation = context.relate(
            concepts[0].id,
            concepts[1].id,
            "supports",
            attributes={"confidence": 0.9},
        )

        self.assertEqual(relation.kind, "supports")
        self.assertEqual(
            relation.attributes["confidence"],
            0.9,
        )

    def test_relations_reject_unknown_source(self) -> None:
        context = SharedContext(
            "unknown-source",
            ["morphism_name"],
        )

        with self.assertRaises(KeyError):
            context.relate(
                "missing-source",
                "missing-target",
                "supports",
            )

    def test_relations_reject_unknown_target(self) -> None:
        context = SharedContext(
            "unknown-target",
            ["morphism_name"],
        )

        context.perform(
            "activity-001",
            identity("cut"),
            (1.0, 2.0),
        )

        concept = context.crystallize()[0]

        with self.assertRaises(KeyError):
            context.relate(
                concept.id,
                "missing-target",
                "supports",
            )

    def test_relational_properties_are_directional(self) -> None:
        context = SharedContext(
            "properties",
            ["morphism_name"],
        )

        context.perform(
            "activity-001",
            identity("cut"),
            (1.0, 2.0),
        )

        context.perform(
            "activity-002",
            identity("join"),
            (3.0, 4.0),
        )

        first, second = context.crystallize()

        context.relate(
            first.id,
            second.id,
            "supports",
        )

        outgoing = context.properties(first.id)
        incoming = context.properties(second.id)

        self.assertEqual(len(outgoing), 1)
        self.assertEqual(outgoing[0].direction, "outgoing")
        self.assertEqual(outgoing[0].neighbor_id, second.id)

        self.assertEqual(len(incoming), 1)
        self.assertEqual(incoming[0].direction, "incoming")
        self.assertEqual(incoming[0].neighbor_id, first.id)

    def test_query_preserves_provenance(self) -> None:
        context = SharedContext(
            "provenance",
            ["morphism_name"],
        )

        context.perform(
            "activity-001",
            identity("cut"),
            (1.0, 2.0),
        )

        concept = context.crystallize()[0]

        result = context.query(concept.id)

        self.assertEqual(
            result["crystallization"]["id"],
            concept.id,
        )

        self.assertEqual(
            result["crystallization"]["activity_ids"],
            ["activity-001"],
        )

        self.assertEqual(
            result["activities"][0]["id"],
            "activity-001",
        )

    def test_query_rejects_unknown_crystallization(self) -> None:
        context = SharedContext(
            "query",
            ["morphism_name"],
        )

        with self.assertRaises(KeyError):
            context.query("missing")

    def test_export_contains_complete_context(self) -> None:
        context = SharedContext(
            "export",
            ["morphism_name"],
            substrate="agnostic",
        )

        context.perform(
            "activity-001",
            identity("cut"),
            (1.0, 2.0),
        )

        context.crystallize()

        exported = context.to_dict()

        self.assertIn("context", exported)
        self.assertIn("activities", exported)
        self.assertIn("topology", exported)

        self.assertEqual(
            exported["context"]["context_id"],
            "export",
        )

        self.assertEqual(len(exported["activities"]), 1)
        self.assertEqual(len(exported["topology"]["objects"]), 1)

    def test_morphism_composition_execution_order(self) -> None:
        scale = Morphism(
            "scale",
            ((2.0,),),
            (0.0,),
        )

        shift = Morphism(
            "shift",
            ((1.0,),),
            (3.0,),
        )

        result = (scale >> shift).apply((4.0,))

        self.assertEqual(result, (11.0,))

    def test_dimension_mismatch_is_rejected(self) -> None:
        first = Morphism(
            "one-dimensional",
            ((1.0,),),
            (0.0,),
        )

        second = Morphism(
            "incompatible",
            ((1.0, 0.0),),
            (0.0,),
        )

        with self.assertRaises(DimensionError):
            first >> second

    def test_invalid_observation_is_rejected(self) -> None:
        activity = Activity.perform(
            "activity-001",
            identity(),
            (1.0, 2.0),
        )

        with self.assertRaises(ObservationError):
            activity.observe("unknown_observation")

    def test_json_lines_cli_new_protocol(self) -> None:
        requests = [
            {
                "op": "create_context",
                "context_id": "cli",
                "observations": ["morphism_name"],
            },
            {
                "op": "perform",
                "context_id": "cli",
                "activity_id": "activity-001",
                "morphism": {
                    "name": "cut",
                    "matrix": [
                        [1.0, 0.0],
                        [0.0, 1.0],
                    ],
                    "bias": [0.0, 0.0],
                },
                "state": [2.0, 3.0],
                "attributes": {"tool": "saw"},
            },
            {
                "op": "crystallize",
                "context_id": "cli",
            },
            {
                "op": "export",
                "context_id": "cli",
            },
        ]

        source = io.StringIO(
            "".join(
                json.dumps(request) + "\n"
                for request in requests
            )
        )

        destination = io.StringIO()

        self.assertEqual(serve(source, destination), 0)

        responses = [
            json.loads(line)
            for line in destination.getvalue().splitlines()
        ]

        self.assertEqual(len(responses), 4)
        self.assertTrue(all(item["ok"] for item in responses))

        self.assertEqual(
            responses[1]["activity"]["id"],
            "activity-001",
        )

        self.assertEqual(
            len(responses[2]["crystallizations"]),
            1,
        )

        self.assertEqual(
            len(responses[3]["result"]["activities"]),
            1,
        )

    def test_json_lines_continues_after_invalid_request(self) -> None:
        requests = [
            {
                "op": "create_context",
                "context_id": "recovery",
                "observations": ["morphism_name"],
            },
            {
                "op": "unknown_operation",
                "context_id": "recovery",
            },
            {
                "op": "export",
                "context_id": "recovery",
            },
        ]

        source = io.StringIO(
            "".join(
                json.dumps(request) + "\n"
                for request in requests
            )
        )

        destination = io.StringIO()

        self.assertEqual(serve(source, destination), 0)

        responses = [
            json.loads(line)
            for line in destination.getvalue().splitlines()
        ]

        self.assertEqual(len(responses), 3)
        self.assertTrue(responses[0]["ok"])
        self.assertFalse(responses[1]["ok"])
        self.assertTrue(responses[2]["ok"])

    def test_json_lines_rejects_nonstandard_numeric_constants(self) -> None:
        source = io.StringIO(
            '{"op":"create_context","context_id":"bad",'
            '"observations":["morphism_name"]}\n'
            '{"op":"perform","context_id":"bad",'
            '"activity_id":"a1","morphism":'
            '{"name":"test","matrix":[[1]],"bias":[0]},'
            '"state":[NaN]}\n'
            '{"op":"export","context_id":"bad"}\n'
        )

        destination = io.StringIO()

        self.assertEqual(serve(source, destination), 0)

        responses = [
            json.loads(line)
            for line in destination.getvalue().splitlines()
        ]

        self.assertEqual(len(responses), 3)
        self.assertTrue(responses[0]["ok"])
        self.assertFalse(responses[1]["ok"])
        self.assertTrue(responses[2]["ok"])


if __name__ == "__main__":
    unittest.main()
