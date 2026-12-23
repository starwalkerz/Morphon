
"""The foundational mathematical primitives of Morphon.

The model distinguishes:
- Morphism: a transformation rule.
- Activity: a recorded occurrence of a transformation.
- Crystallization: a context-dependent abstraction of activities.
- Property: a relational projection, never an intrinsic entity attribute.

V² is the conceptual name for crystallization. It is not defined as f composed
with f, nor as a fixed-point search.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import math
from typing import Any, Mapping, Sequence

Vector = tuple[float, ...]
Matrix = tuple[tuple[float, ...], ...]


class MorphonError(ValueError):
    """Base error for invalid Morphon values."""


class DimensionError(MorphonError):
    """A vector or transformation has an incompatible dimension."""


class ObservationError(MorphonError):
    """An observation requested by a crystallization is not defined."""


def _finite_vector(values: Sequence[float]) -> Vector:
    try:
        result = tuple(float(value) for value in values)
    except (TypeError, ValueError, OverflowError) as exc:
        raise MorphonError("vector coordinates must be real numbers") from exc

    if not result:
        raise DimensionError("vectors must have at least one coordinate")

    if not all(math.isfinite(value) for value in result):
        raise MorphonError("coordinates must be finite")

    return result


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise MorphonError("value must be deterministically JSON-serializable") from exc


def _stable_id(value: Any) -> str:
    encoded = _canonical_json(value).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _validate_json_value(value: Any, path: str = "value") -> None:
    if value is None or isinstance(value, (str, bool, int)):
        return

    if isinstance(value, float):
        if not math.isfinite(value):
            raise MorphonError(f"{path} must be finite")
        return

    if isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _validate_json_value(item, f"{path}[{index}]")
        return

    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                raise MorphonError(f"{path} keys must be strings")
            _validate_json_value(item, f"{path}.{key}")
        return

    raise MorphonError(
        f"{path} contains unsupported value type {type(value).__name__}"
    )


@dataclass(frozen=True, slots=True)
class Morphism:
    """A deterministic affine transformation f(x) = A x + b.

    ``f >> g`` means execute f and then g. The resulting transformation is
    mathematical composition g ∘ f.

    A morphism defines a transformation rule. It is not itself a crystallized
    concept and does not imply that the transformation has been performed.
    """

    name: str
    matrix: Matrix
    bias: Vector

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise MorphonError("morphism name must not be empty")

        try:
            matrix = tuple(
                tuple(float(value) for value in row)
                for row in self.matrix
            )
        except (TypeError, ValueError, OverflowError) as exc:
            raise MorphonError("matrix entries must be real numbers") from exc

        bias = _finite_vector(self.bias)

        if not matrix or not matrix[0]:
            raise DimensionError("matrix must be non-empty")

        columns = len(matrix[0])

        if any(len(row) != columns for row in matrix):
            raise DimensionError("matrix rows must have equal length")

        if len(matrix) != len(bias):
            raise DimensionError(
                "bias length must equal matrix output dimension"
            )

        if not all(
            math.isfinite(value)
            for row in matrix
            for value in row
        ):
            raise MorphonError("matrix coordinates must be finite")

        object.__setattr__(self, "matrix", matrix)
        object.__setattr__(self, "bias", bias)

    @property
    def input_dim(self) -> int:
        return len(self.matrix[0])

    @property
    def output_dim(self) -> int:
        return len(self.matrix)

    @property
    def id(self) -> str:
        return _stable_id(self.to_dict())

    def apply(self, state: Sequence[float]) -> Vector:
        """Apply the affine transformation to a state."""
        vector = _finite_vector(state)

        if len(vector) != self.input_dim:
            raise DimensionError(
                f"{self.name!r} expects {self.input_dim} coordinates, "
                f"received {len(vector)}"
            )

        result = tuple(
            sum(
                weight * coordinate
                for weight, coordinate in zip(row, vector)
            ) + offset
            for row, offset in zip(self.matrix, self.bias)
        )

        return _finite_vector(result)

    def then(
        self,
        following: Morphism,
        *,
        name: str | None = None,
    ) -> Morphism:
        """Compose in execution order.

        The returned transformation is ``following ∘ self``.
        """
        if self.output_dim != following.input_dim:
            raise DimensionError(
                f"cannot compose output dimension {self.output_dim} "
                f"with input dimension {following.input_dim}"
            )

        matrix = tuple(
            tuple(
                sum(
                    following.matrix[row][k] * self.matrix[k][column]
                    for k in range(self.output_dim)
                )
                for column in range(self.input_dim)
            )
            for row in range(following.output_dim)
        )

        bias = tuple(
            sum(
                following.matrix[row][k] * self.bias[k]
                for k in range(self.output_dim)
            ) + following.bias[row]
            for row in range(following.output_dim)
        )

        return Morphism(
            name or f"{self.name}>>{following.name}",
            matrix,
            bias,
        )

    def __rshift__(self, following: Morphism) -> Morphism:
        return self.then(following)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "matrix": [list(row) for row in self.matrix],
            "bias": list(self.bias),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Morphism:
        return cls(
            name=str(data["name"]),
            matrix=tuple(
                tuple(float(value) for value in row)
                for row in data["matrix"]
            ),
            bias=tuple(float(value) for value in data["bias"]),
        )


@dataclass(frozen=True, slots=True)
class Activity:
    """A recorded occurrence of a morphism acting on a state.

    The output is calculated from the morphism and input state. An Activity
    therefore records an actual modeled transformation occurrence, rather
    than merely naming a transformation rule.
    """

    id: str
    morphism: Morphism
    input_state: Vector
    output_state: Vector
    attributes: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise MorphonError("activity id must not be empty")

        if not isinstance(self.morphism, Morphism):
            raise MorphonError("activity must reference a Morphism")

        input_state = _finite_vector(self.input_state)
        output_state = _finite_vector(self.output_state)

        if len(input_state) != self.morphism.input_dim:
            raise DimensionError(
                "activity input state does not match morphism input dimension"
            )

        if len(output_state) != self.morphism.output_dim:
            raise DimensionError(
                "activity output state does not match morphism output dimension"
            )

        expected_output = self.morphism.apply(input_state)

        if output_state != expected_output:
            raise MorphonError(
                "activity output state does not equal the morphism applied "
                "to its input state"
            )

        attributes = dict(self.attributes)
        _validate_json_value(attributes, "activity attributes")

        object.__setattr__(self, "input_state", input_state)
        object.__setattr__(self, "output_state", output_state)
        object.__setattr__(self, "attributes", attributes)

    @classmethod
    def perform(
        cls,
        activity_id: str,
        morphism: Morphism,
        state: Sequence[float],
        *,
        attributes: Mapping[str, Any] | None = None,
    ) -> Activity:
        """Record one application of a morphism."""
        input_state = _finite_vector(state)
        output_state = morphism.apply(input_state)

        return cls(
            id=activity_id,
            morphism=morphism,
            input_state=input_state,
            output_state=output_state,
            attributes=dict(attributes or {}),
        )

    def observe(self, key: str) -> Any:
        """Return one explicitly supported observation of this activity.

        Observation keys are deliberately explicit. A context cannot silently
        inspect arbitrary implementation details.
        """
        observations: dict[str, Any] = {
            "morphism_name": self.morphism.name,
            "morphism_matrix": self.morphism.matrix,
            "morphism_bias": self.morphism.bias,
            "morphism_input_dim": self.morphism.input_dim,
            "morphism_output_dim": self.morphism.output_dim,
            "input_state": self.input_state,
            "output_state": self.output_state,
        }

        if key in observations:
            return observations[key]

        if key.startswith("attribute:"):
            attribute_name = key.partition(":")[2]

            if not attribute_name:
                raise ObservationError(
                    "attribute observation requires an attribute name"
                )

            return self.attributes.get(attribute_name)

        raise ObservationError(f"unsupported observation key: {key}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "morphism": self.morphism.to_dict(),
            "input_state": list(self.input_state),
            "output_state": list(self.output_state),
            "attributes": dict(self.attributes),
        }


@dataclass(frozen=True, slots=True)
class Crystallization:
    """A concept-level representation abstracted from activities.

    A crystallization is indexed by a context and its observation regime.
    Its signature records what the context considers relevant. Its activity
    identifiers preserve the derivation from activity to concept.

    It is not defined as a fixed point of a transformation.
    """

    id: str
    context_id: str
    label: str
    observations: tuple[str, ...]
    signature: tuple[Any, ...]
    activity_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("id", "context_id", "label"):
            value = getattr(self, name)

            if not isinstance(value, str) or not value.strip():
                raise MorphonError(
                    f"crystallization {name} must not be empty"
                )

        observations = tuple(self.observations)
        signature = tuple(self.signature)
        activity_ids = tuple(self.activity_ids)

        if not observations:
            raise MorphonError(
                "crystallization must declare its observations"
            )

        if len(observations) != len(signature):
            raise MorphonError(
                "crystallization signature must match its observations"
            )

        if not activity_ids:
            raise MorphonError(
                "crystallization must derive from at least one activity"
            )

        if len(activity_ids) != len(set(activity_ids)):
            raise MorphonError(
                "crystallization activity identifiers must be unique"
            )

        _validate_json_value(signature, "crystallization signature")

        object.__setattr__(self, "observations", observations)
        object.__setattr__(self, "signature", signature)
        object.__setattr__(self, "activity_ids", activity_ids)

    @classmethod
    def from_activities(
        cls,
        context_id: str,
        activities: Sequence[Activity],
        observations: Sequence[str],
        *,
        label: str,
    ) -> Crystallization:
        """Crystallize activities that share the selected observations.

        This constructor requires all supplied activities to have the same
        observation signature. Grouping a larger collection is performed by
        the ``crystallize`` function below.
        """
        activity_list = tuple(activities)
        observation_keys = tuple(observations)

        if not activity_list:
            raise MorphonError(
                "cannot crystallize an empty activity collection"
            )

        if not observation_keys:
            raise MorphonError(
                "crystallization requires at least one observation"
            )

        signatures = {
            _canonical_json(
                [activity.observe(key) for key in observation_keys]
            )
            for activity in activity_list
        }

        if len(signatures) != 1:
            raise MorphonError(
                "activities do not share the selected observation signature"
            )

        signature = tuple(
            activity_list[0].observe(key)
            for key in observation_keys
        )

        payload = {
            "context_id": context_id,
            "observations": list(observation_keys),
            "signature": signature,
        }

        return cls(
            id=_stable_id(payload),
            context_id=context_id,
            label=label,
            observations=observation_keys,
            signature=signature,
            activity_ids=tuple(
                sorted(activity.id for activity in activity_list)
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "context_id": self.context_id,
            "label": self.label,
            "observations": list(self.observations),
            "signature": list(self.signature),
            "activity_ids": list(self.activity_ids),
        }


def crystallize(
    context_id: str,
    activities: Sequence[Activity],
    observations: Sequence[str],
) -> tuple[Crystallization, ...]:
    """Group activities by a context-selected observation signature.

    The resulting crystallizations are deterministic for the same context,
    activities, and observations. Activity identifiers are retained so that
    each concept remains traceable to its modeled activity.
    """
    if not isinstance(context_id, str) or not context_id.strip():
        raise MorphonError("context_id must not be empty")

    activity_list = tuple(activities)
    observation_keys = tuple(observations)

    if not observation_keys:
        raise MorphonError(
            "crystallization requires at least one observation"
        )

    activity_ids = [activity.id for activity in activity_list]

    if len(activity_ids) != len(set(activity_ids)):
        raise MorphonError("activity identifiers must be unique")

    groups: dict[str, list[Activity]] = {}

    for activity in activity_list:
        signature = tuple(
            activity.observe(key)
            for key in observation_keys
        )
        signature_key = _canonical_json(signature)
        groups.setdefault(signature_key, []).append(activity)

    results: list[Crystallization] = []

    for signature_key in sorted(groups):
        group = groups[signature_key]
        first = group[0]

        label = first.morphism.name

        results.append(
            Crystallization.from_activities(
                context_id,
                group,
                observation_keys,
                label=label,
            )
        )

    return tuple(results)


@dataclass(frozen=True, slots=True)
class Property:
    """A context-relative projection of a relation.

    A property is derived from a connection to another concept. It is not
    stored as an intrinsic attribute of the concept itself.
    """

    relation: str
    neighbor_id: str
    direction: str
    relation_id: str

    def __post_init__(self) -> None:
        for name in (
            "relation",
            "neighbor_id",
            "relation_id",
        ):
            value = getattr(self, name)

            if not isinstance(value, str) or not value.strip():
                raise MorphonError(
                    f"property {name} must not be empty"
                )

        if self.direction not in {"incoming", "outgoing"}:
            raise MorphonError(
                "property direction must be 'incoming' or 'outgoing'"
            )

    def to_dict(self) -> dict[str, str]:
        return {
            "relation": self.relation,
            "neighbor_id": self.neighbor_id,
            "direction": self.direction,
            "relation_id": self.relation_id,
        }
