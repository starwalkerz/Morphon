
"""The shared semantic context of Morphon.

Context is the shared environment in which:
- activities are recorded;
- crystallizations emerge under declared observations;
- crystallizations participate in typed relations;
- relational properties can be inspected;
- activities can be routed to compatible semantic contexts.

Context is not merely a numerical coordinate space.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from morphon.primitives import (
    Activity,
    Crystallization,
    Morphism,
    MorphonError,
    Property,
    crystallize,
)
from morphon.topology import Relation, SemanticTopology


@dataclass(frozen=True, slots=True)
class Context:
    """An explicitly declared semantic environment.

    The observation regime determines which aspects of activity are relevant
    when crystallizations are formed.

    The substrate is descriptive metadata. It does not impose a particular
    numerical, physical, computational, or philosophical foundation.
    """

    context_id: str
    observations: tuple[str, ...]
    substrate: str = "agnostic"

    def __post_init__(self) -> None:
        if not isinstance(self.context_id, str) or not self.context_id.strip():
            raise MorphonError("context_id must not be empty")

        if not isinstance(self.substrate, str) or not self.substrate.strip():
            raise MorphonError("substrate must not be empty")

        observations = tuple(self.observations)

        if not observations:
            raise MorphonError(
                "context must declare at least one observation"
            )

        if any(
            not isinstance(observation, str) or not observation.strip()
            for observation in observations
        ):
            raise MorphonError(
                "observation names must be non-empty strings"
            )

        if len(observations) != len(set(observations)):
            raise MorphonError(
                "context observations must be unique"
            )

        supported = {
            "morphism_name",
            "morphism_matrix",
            "morphism_bias",
            "morphism_input_dim",
            "morphism_output_dim",
            "input_state",
            "output_state",
        }

        for observation in observations:
            if observation in supported:
                continue

            if observation.startswith("attribute:"):
                if not observation.partition(":")[2]:
                    raise MorphonError(
                        "attribute observation requires an attribute name"
                    )
                continue

            raise MorphonError(
                f"unsupported context observation: {observation}"
            )

        object.__setattr__(self, "observations", observations)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the context definition."""
        return {
            "context_id": self.context_id,
            "observations": list(self.observations),
            "substrate": self.substrate,
        }


class SharedContext:
    """A bounded shared environment for activities and crystallizations.

    The context owns the activity records and their crystallizations. Its
    SemanticTopology organizes the relations between those crystallizations.

    A context's observation regime is explicit and stable for its lifetime.
    Different contexts may observe the same activities differently and
    therefore produce different crystallizations.
    """

    def __init__(
        self,
        context_id: str,
        observations: Sequence[str],
        *,
        substrate: str = "agnostic",
    ) -> None:
        self.context = Context(
            context_id=context_id,
            observations=tuple(observations),
            substrate=substrate,
        )

        self.topology = SemanticTopology(context_id)

        self._activities: dict[str, Activity] = {}

    @property
    def context_id(self) -> str:
        return self.context.context_id

    @property
    def observations(self) -> tuple[str, ...]:
        return self.context.observations

    @property
    def substrate(self) -> str:
        return self.context.substrate

    @property
    def activities(self) -> tuple[Activity, ...]:
        """Return recorded activities in deterministic identifier order."""
        return tuple(
            self._activities[key]
            for key in sorted(self._activities)
        )

    @property
    def crystallizations(self) -> tuple[Crystallization, ...]:
        return self.topology.crystallizations

    @property
    def relations(self) -> tuple[Relation, ...]:
        return self.topology.relations

    def add_activity(self, activity: Activity) -> Activity:
        """Record an already constructed activity in this context."""
        if not isinstance(activity, Activity):
            raise TypeError("activity must be an Activity instance")

        previous = self._activities.get(activity.id)

        if previous is not None and previous != activity:
            raise MorphonError("activity identifier collision")

        self._activities[activity.id] = activity

        return activity

    def perform(
        self,
        activity_id: str,
        morphism: Morphism,
        state: Sequence[float],
        *,
        attributes: Mapping[str, Any] | None = None,
    ) -> Activity:
        """Execute a morphism on a state and record the resulting activity."""
        activity = Activity.perform(
            activity_id,
            morphism,
            state,
            attributes=attributes,
        )

        return self.add_activity(activity)

    def crystallize(self) -> tuple[Crystallization, ...]:
        """Derive concepts from recorded activities under this context.

        Activities with identical selected observations are grouped into the
        same crystallization. Existing crystallizations are retained when
        unchanged, and newly derived crystallizations are added to the
        topology.
        """
        concepts = crystallize(
            context_id=self.context_id,
            activities=self.activities,
            observations=self.observations,
        )

        for concept in concepts:
            self.topology.add_crystallization(concept)

        return concepts

    def relate(
        self,
        source_id: str,
        target_id: str,
        kind: str,
        *,
        attributes: Mapping[str, Any] | None = None,
    ) -> Relation:
        """Connect two crystallizations with a typed semantic relation."""
        return self.topology.add_relation(
            source_id,
            target_id,
            kind,
            attributes=attributes,
        )

    def properties(
        self,
        crystallization_id: str,
    ) -> tuple[Property, ...]:
        """Return relational properties projected from topology."""
        return self.topology.properties(crystallization_id)

    def query(self, crystallization_id: str) -> dict[str, Any]:
        """Inspect a crystallization, its derivation, and its relations."""
        concept = next(
            (
                item
                for item in self.crystallizations
                if item.id == crystallization_id
            ),
            None,
        )

        if concept is None:
            raise KeyError(crystallization_id)

        activity_by_id = {
            activity.id: activity
            for activity in self.activities
        }

        derived_activities = [
            activity_by_id[activity_id].to_dict()
            for activity_id in concept.activity_ids
            if activity_id in activity_by_id
        ]

        return {
            "context": self.context.to_dict(),
            "crystallization": concept.to_dict(),
            "activities": derived_activities,
            "properties": [
                item.to_dict()
                for item in self.properties(crystallization_id)
            ],
            "relations": [
                item.to_dict()
                for item in self.topology.related(crystallization_id)
            ],
        }

    def to_dict(self) -> dict[str, Any]:
        """Serialize the complete shared context."""
        return {
            "context": self.context.to_dict(),
            "activities": [
                activity.to_dict()
                for activity in self.activities
            ],
            "topology": self.topology.to_dict(),
        }


class ContextRouter:
    """Route activities to contexts with compatible observation regimes.

    A context is compatible when every observation it declares is available
    and non-null in the incoming activity.

    Routing is deterministic and does not infer missing information,
    calculate probabilities, or arbitrarily resolve ambiguity.

    Multiple contexts may be compatible with the same activity.
    """

    def __init__(
        self,
        contexts: Sequence[SharedContext] = (),
    ) -> None:
        self._contexts: dict[str, SharedContext] = {}

        for context in contexts:
            self.register(context)

    @property
    def contexts(self) -> tuple[SharedContext, ...]:
        """Return registered contexts in deterministic identifier order."""
        return tuple(
            self._contexts[key]
            for key in sorted(self._contexts)
        )

    def register(self, context: SharedContext) -> SharedContext:
        """Register a shared context.

        Registering the same instance again is harmless. A different
        instance with an existing context identifier is rejected.
        """
        if not isinstance(context, SharedContext):
            raise TypeError(
                "context must be a SharedContext instance"
            )

        existing = self._contexts.get(context.context_id)

        if existing is not None and existing is not context:
            raise MorphonError(
                f"context identifier already registered: "
                f"{context.context_id}"
            )

        self._contexts[context.context_id] = context

        return context

    @staticmethod
    def is_compatible(
        activity: Activity,
        context: SharedContext,
    ) -> bool:
        """Check whether an activity satisfies a context's observations.

        Every declared observation must resolve to a non-null value.

        Zero, False, and empty strings remain valid observed values.
        Missing or explicitly null attributes are not considered available.
        """
        if not isinstance(activity, Activity):
            raise TypeError("activity must be an Activity instance")

        if not isinstance(context, SharedContext):
            raise TypeError("context must be a SharedContext instance")

        return all(
            activity.observe(observation) is not None
            for observation in context.observations
        )

    def route(
        self,
        activity: Activity,
    ) -> tuple[SharedContext, ...]:
        """Return every context compatible with an incoming activity.

        An empty tuple means no registered context currently satisfies
        the activity's observation requirements.

        Multiple returned contexts represent unresolved ambiguity.
        """
        if not isinstance(activity, Activity):
            raise TypeError("activity must be an Activity instance")

        return tuple(
            context
            for context in self.contexts
            if self.is_compatible(activity, context)
        )

    def project(
        self,
        activity: Activity,
    ) -> tuple[SharedContext, ...]:
        """Record the same activity in every compatible context.

        The original Activity object is preserved. No copies, mutations,
        crystallizations, or contextual interpretations are performed here.

        Each receiving context can subsequently crystallize the activity
        under its own observation regime.
        """
        candidates = self.route(activity)

        for context in candidates:
            context.add_activity(activity)

        return candidates
