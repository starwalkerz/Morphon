
"""Optional context interpretation module for Morphon.

The ContextInterpreter evaluates contextual evidence against registered
SharedContext instances and identifies compatible interpretations.

It supports:
- sourced observations and provenance;
- optional affective observations;
- human, agent, literary, media and other evidence sources;
- multiple compatible contexts;
- relationships between concurrent contexts;
- explicit uncertainty without arbitrary classification.

The interpreter does not modify activities, morphisms, crystallizations,
or the semantic topology.

No external dependencies are required.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from morphon.context import SharedContext
from morphon.primitives import MorphonError


_EVIDENCE_MODES = {
    "observed",
    "expressed",
    "represented",
    "inferred",
}


@dataclass(frozen=True, slots=True)
class Evidence:
    """A sourced observation available to contextual interpretation.

    The observation name should correspond to a declared Context
    observation, for example:

        attribute:substance
        attribute:era
        attribute:practice

    Evidence records where information originated and whether it was
    directly observed, expressed, represented or inferred.
    """

    observation: str
    value: Any
    source_type: str
    source_id: str | None = None
    mode: str = "observed"
    confidence: float | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.observation, str) or not self.observation.strip():
            raise MorphonError("evidence observation must not be empty")

        if self.value is None:
            raise MorphonError("evidence value must not be null")

        if not isinstance(self.source_type, str) or not self.source_type.strip():
            raise MorphonError("evidence source_type must not be empty")

        if self.source_id is not None and not isinstance(self.source_id, str):
            raise MorphonError("evidence source_id must be a string or None")

        if self.mode not in _EVIDENCE_MODES:
            raise MorphonError(
                f"unsupported evidence mode: {self.mode}"
            )

        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not 0.0 <= self.confidence <= 1.0
            ):
                raise MorphonError(
                    "evidence confidence must be between 0 and 1"
                )

        if self.description is not None and not isinstance(
            self.description, str
        ):
            raise MorphonError(
                "evidence description must be a string or None"
            )


@dataclass(frozen=True, slots=True)
class AffectiveObservation:
    """An affective characteristic expressed or represented by a source.

    An affective observation does not assert that the source actually
    experiences the emotion.

    Examples:
        A human reports fear.
        An agent expresses frustration.
        A literary narrator describes grief.
        A film represents excitement.

    Affective observations are optional and are not required for
    contextual interpretation.
    """

    label: str
    source_type: str
    mode: str
    source_id: str | None = None
    confidence: float | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.label, str) or not self.label.strip():
            raise MorphonError("affective label must not be empty")

        if not isinstance(self.source_type, str) or not self.source_type.strip():
            raise MorphonError(
                "affective source_type must not be empty"
            )

        if self.mode not in _EVIDENCE_MODES:
            raise MorphonError(
                f"unsupported affective observation mode: {self.mode}"
            )

        if self.source_id is not None and not isinstance(self.source_id, str):
            raise MorphonError(
                "affective source_id must be a string or None"
            )

        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not 0.0 <= self.confidence <= 1.0
            ):
                raise MorphonError(
                    "affective confidence must be between 0 and 1"
                )

        if self.description is not None and not isinstance(
            self.description, str
        ):
            raise MorphonError(
                "affective description must be a string or None"
            )

    def as_evidence(self) -> Evidence:
        """Expose affect as an optional contextual observation.

        A context must explicitly declare attribute:affect to use this
        observation as a compatibility requirement.
        """
        return Evidence(
            observation="attribute:affect",
            value=self.label,
            source_type=self.source_type,
            source_id=self.source_id,
            mode=self.mode,
            confidence=self.confidence,
            description=self.description,
        )


@dataclass(frozen=True, slots=True)
class ConcurrentContextRelation:
    """A typed relationship between two registered contexts.

    Examples include:
        contains
        overlaps
        conflicts_with
        depends_on
        occurs_with
        independent_of

    Relations are explicit. Mere coexistence does not establish
    semantic relevance.
    """

    source_context_id: str
    target_context_id: str
    kind: str

    def __post_init__(self) -> None:
        for name, value in (
            ("source_context_id", self.source_context_id),
            ("target_context_id", self.target_context_id),
            ("kind", self.kind),
        ):
            if not isinstance(value, str) or not value.strip():
                raise MorphonError(f"{name} must not be empty")

        if self.source_context_id == self.target_context_id:
            raise MorphonError(
                "a context cannot have a relation to itself"
            )


@dataclass(frozen=True, slots=True)
class ContextCandidate:
    """The result of evaluating one context against available evidence."""

    context_id: str
    compatible: bool
    matched_observations: tuple[str, ...]
    missing_observations: tuple[str, ...]

    @property
    def complete(self) -> bool:
        """Whether every declared observation is available."""
        return self.compatible


@dataclass(frozen=True, slots=True)
class ContextualInterpretation:
    """An interpretation result preserving ambiguity and provenance."""

    subject_id: str | None
    candidates: tuple[ContextCandidate, ...]
    affective_observations: tuple[AffectiveObservation, ...]
    concurrent_relations: tuple[ConcurrentContextRelation, ...]
    status: str

    @property
    def compatible_candidates(self) -> tuple[ContextCandidate, ...]:
        """Return all contexts satisfying their observation requirements."""
        return tuple(
            candidate
            for candidate in self.candidates
            if candidate.compatible
        )

    @property
    def candidate_context_ids(self) -> tuple[str, ...]:
        """Return compatible context identifiers in deterministic order."""
        return tuple(
            candidate.context_id
            for candidate in self.compatible_candidates
        )


class ContextInterpreter:
    """Interpret evidence against multiple concurrent semantic contexts.

    The interpreter evaluates observation compatibility without assuming
    that a single candidate must be correct.

    Affective observations are optional. They contribute to interpretation
    only when explicitly supplied as evidence or used by a future
    interpretation strategy.

    Concurrent context relationships are separately declared and do not
    alter the underlying SharedContext instances.
    """

    def __init__(
        self,
        contexts: Sequence[SharedContext] = (),
        relations: Sequence[ConcurrentContextRelation] = (),
    ) -> None:
        self._contexts: dict[str, SharedContext] = {}
        self._relations: list[ConcurrentContextRelation] = []

        for context in contexts:
            self.register(context)

        for relation in relations:
            self.add_relation(relation)

    @property
    def contexts(self) -> tuple[SharedContext, ...]:
        """Return registered contexts in deterministic order."""
        return tuple(
            self._contexts[key]
            for key in sorted(self._contexts)
        )

    @property
    def relations(self) -> tuple[ConcurrentContextRelation, ...]:
        """Return declared concurrent-context relationships."""
        return tuple(self._relations)

    def register(self, context: SharedContext) -> SharedContext:
        """Register a semantic context."""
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

    def add_relation(
        self,
        relation: ConcurrentContextRelation,
    ) -> ConcurrentContextRelation:
        """Register an explicit relationship between concurrent contexts."""
        if not isinstance(relation, ConcurrentContextRelation):
            raise TypeError(
                "relation must be a ConcurrentContextRelation instance"
            )

        if relation.source_context_id not in self._contexts:
            raise MorphonError(
                f"unknown source context: {relation.source_context_id}"
            )

        if relation.target_context_id not in self._contexts:
            raise MorphonError(
                f"unknown target context: {relation.target_context_id}"
            )

        if relation in self._relations:
            return relation

        self._relations.append(relation)

        return relation

    @staticmethod
    def evaluate(
        context: SharedContext,
        evidence: Sequence[Evidence],
    ) -> ContextCandidate:
        """Evaluate observation compatibility for one context.

        An observation is available when at least one supplied Evidence
        instance has the exact declared observation name and a non-null
        value.

        This method does not infer missing observations or evaluate
        semantic correctness.
        """
        if not isinstance(context, SharedContext):
            raise TypeError(
                "context must be a SharedContext instance"
            )

        available = {
            item.observation
            for item in evidence
            if isinstance(item, Evidence) and item.value is not None
        }

        matched = tuple(
            observation
            for observation in context.observations
            if observation in available
        )

        missing = tuple(
            observation
            for observation in context.observations
            if observation not in available
        )

        return ContextCandidate(
            context_id=context.context_id,
            compatible=not missing,
            matched_observations=matched,
            missing_observations=missing,
        )

    def interpret(
        self,
        evidence: Sequence[Evidence],
        *,
        subject_id: str | None = None,
        affective: Sequence[AffectiveObservation] = (),
    ) -> ContextualInterpretation:
        """Evaluate evidence against all registered contexts.

        The result preserves all compatible candidates.

        Status values:
            no_match:
                No context satisfies all declared observations.

            single_candidate:
                Exactly one context satisfies all declared observations.
                This is not proof that its interpretation is correct.

            ambiguous:
                Multiple contexts satisfy their observation requirements.
        """
        evidence = tuple(evidence)
        affective = tuple(affective)

        if any(not isinstance(item, Evidence) for item in evidence):
            raise TypeError(
                "evidence must contain only Evidence instances"
            )

        if any(
            not isinstance(item, AffectiveObservation)
            for item in affective
        ):
            raise TypeError(
                "affective must contain only AffectiveObservation instances"
            )

        if subject_id is not None:
            if not isinstance(subject_id, str) or not subject_id.strip():
                raise MorphonError(
                    "subject_id must be a non-empty string or None"
                )

        candidates = tuple(
            self.evaluate(context, evidence)
            for context in self.contexts
        )

        compatible_ids = {
            candidate.context_id
            for candidate in candidates
            if candidate.compatible
        }

        if len(compatible_ids) == 0:
            status = "no_match"
        elif len(compatible_ids) == 1:
            status = "single_candidate"
        else:
            status = "ambiguous"

        # Only relationships between simultaneously compatible contexts
        # are included in this situational interpretation.
        concurrent_relations = tuple(
            relation
            for relation in self.relations
            if (
                relation.source_context_id in compatible_ids
                and relation.target_context_id in compatible_ids
            )
        )

        return ContextualInterpretation(
            subject_id=subject_id,
            candidates=candidates,
            affective_observations=affective,
            concurrent_relations=concurrent_relations,
            status=status,
        )
