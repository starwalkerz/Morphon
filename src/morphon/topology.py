
"""The relational topology of crystallized concepts.

SemanticTopology organizes crystallizations and typed relations between them.

It is deliberately not a general-purpose knowledge graph. Its purpose is to
represent the relational structure through which crystallized concepts acquire
connections and participate in semantic flow.

Relations are not assumed to be numerical transformations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from typing import Any, Mapping

from morphon.primitives import Crystallization, MorphonError, Property


def _stable_id(value: Any) -> str:
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class Relation:
    """A typed directed connection between two crystallizations.

    The relation identifies:
    - its source crystallization;
    - its target crystallization;
    - the semantic type of the connection;
    - optional contextual attributes describing the connection.

    A relation does not automatically imply causation, temporal precedence,
    hierarchy, or mathematical composition. Those meanings must be explicitly
    represented by the relation type and the surrounding model.
    """

    source_id: str
    target_id: str
    kind: str
    attributes: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("source_id", "target_id", "kind"):
            value = getattr(self, name)

            if not isinstance(value, str) or not value.strip():
                raise MorphonError(
                    f"relation {name} must not be empty"
                )

        attributes = dict(self.attributes)

        try:
            json.dumps(
                attributes,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise MorphonError(
                "relation attributes must be JSON-serializable"
            ) from exc

        object.__setattr__(self, "attributes", attributes)

    @property
    def id(self) -> str:
        """Return a deterministic identifier for this relation."""
        return _stable_id({
            "source_id": self.source_id,
            "target_id": self.target_id,
            "kind": self.kind,
            "attributes": dict(self.attributes),
        })

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "kind": self.kind,
            "attributes": dict(self.attributes),
        }


class SemanticTopology:
    """A relational structure over crystallized concepts.

    The topology contains crystallizations as its objects and typed directed
    relations as its connections.

    It does not impose a universal numerical metric on concepts. Nor does it
    assume that every relation can be composed. Composition requires an
    explicitly defined semantic rule and is not inferred merely because two
    relations share an endpoint.
    """

    def __init__(self, context_id: str) -> None:
        if not isinstance(context_id, str) or not context_id.strip():
            raise MorphonError("topology context_id must not be empty")

        self.context_id = context_id
        self._objects: dict[str, Crystallization] = {}
        self._relations: dict[str, Relation] = {}

    @property
    def objects(self) -> tuple[Crystallization, ...]:
        """Return crystallizations in deterministic identifier order."""
        return tuple(
            self._objects[key]
            for key in sorted(self._objects)
        )

    @property
    def crystallizations(self) -> tuple[Crystallization, ...]:
        """Explicitly named view of the topology's objects."""
        return self.objects

    @property
    def relations(self) -> tuple[Relation, ...]:
        """Return relations in deterministic identifier order."""
        return tuple(
            self._relations[key]
            for key in sorted(self._relations)
        )

    def add_object(self, crystallization: Crystallization) -> None:
        """Add a crystallization to this topology."""
        if not isinstance(crystallization, Crystallization):
            raise TypeError("topology objects must be Crystallization instances")

        if crystallization.context_id != self.context_id:
            raise MorphonError(
                "crystallization belongs to a different context"
            )

        previous = self._objects.get(crystallization.id)

        if previous is not None and previous != crystallization:
            raise MorphonError(
                "crystallization identifier collision"
            )

        self._objects[crystallization.id] = crystallization

    def add_crystallization(
        self,
        crystallization: Crystallization,
    ) -> None:
        """Add a crystallization using its explicit model name."""
        self.add_object(crystallization)

    def add_relation(
        self,
        source_id: str,
        target_id: str,
        kind: str,
        *,
        attributes: Mapping[str, Any] | None = None,
    ) -> Relation:
        """Add a typed directed relation between existing crystallizations."""
        if source_id not in self._objects:
            raise KeyError(f"unknown source crystallization: {source_id}")

        if target_id not in self._objects:
            raise KeyError(f"unknown target crystallization: {target_id}")

        relation = Relation(
            source_id=source_id,
            target_id=target_id,
            kind=kind,
            attributes=dict(attributes or {}),
        )

        previous = self._relations.get(relation.id)

        if previous is not None and previous != relation:
            raise MorphonError("relation identifier collision")

        self._relations[relation.id] = relation

        return relation

    def properties(
        self,
        crystallization_id: str,
    ) -> tuple[Property, ...]:
        """Project the crystallization's relations as contextual properties.

        These properties are derived from connections. They are not intrinsic
        attributes stored on the crystallization.
        """
        if crystallization_id not in self._objects:
            raise KeyError(crystallization_id)

        result: list[Property] = []

        for relation in self.relations:
            if relation.source_id == crystallization_id:
                result.append(
                    Property(
                        relation=relation.kind,
                        neighbor_id=relation.target_id,
                        direction="outgoing",
                        relation_id=relation.id,
                    )
                )

            if relation.target_id == crystallization_id:
                result.append(
                    Property(
                        relation=relation.kind,
                        neighbor_id=relation.source_id,
                        direction="incoming",
                        relation_id=relation.id,
                    )
                )

        return tuple(sorted(
            result,
            key=lambda item: (
                item.direction,
                item.relation,
                item.neighbor_id,
                item.relation_id,
            ),
        ))

    def related(
        self,
        crystallization_id: str,
        *,
        direction: str = "both",
    ) -> tuple[Relation, ...]:
        """Return relations connected to a crystallization.

        Direction may be 'incoming', 'outgoing', or 'both'.
        """
        if crystallization_id not in self._objects:
            raise KeyError(crystallization_id)

        if direction not in {"incoming", "outgoing", "both"}:
            raise ValueError(
                "direction must be 'incoming', 'outgoing', or 'both'"
            )

        result = []

        for relation in self.relations:
            outgoing = relation.source_id == crystallization_id
            incoming = relation.target_id == crystallization_id

            if direction == "outgoing" and outgoing:
                result.append(relation)
            elif direction == "incoming" and incoming:
                result.append(relation)
            elif direction == "both" and (outgoing or incoming):
                result.append(relation)

        return tuple(result)

    def to_dict(self) -> dict[str, Any]:
        return {
            "context_id": self.context_id,
            "objects": [
                item.to_dict()
                for item in self.objects
            ],
            "relations": [
                item.to_dict()
                for item in self.relations
            ],
        }
