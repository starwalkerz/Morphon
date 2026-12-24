# Morphon

**Morphon** is a minimal, standalone, transformation-first semantic kernel. Thanks, Rudolf Steiner.

It provides a small foundation for recording transformations, deriving concepts from observed activity, and relating those concepts within an explicit shared context.

Morphon is an independent toolkit. It does not wrap an LLM, depend on another reasoning system, or prescribe a particular model.

- Python 3.11+
- Zero third-party runtime dependencies
- MIT licensed
- Finite-dimensional affine transformations
- Explicit observation regimes
- Derived crystallizations with activity provenance
- Lightweight directed semantic relations
- Deterministic identifiers and JSON serialization
- JSON Lines command-line interface
- No network calls or model SDKs

## The four layers

### 1. V — Activity

A `Morphism` represents a transformation between finite-dimensional real vector spaces:

\[
f: X \rightarrow Y
\]

The initial implementation supports affine transformations:

\[
f(x) = Ax + b
\]

Morphisms can be composed using `>>`:

```python
combined = first_morphism >> second_morphism
```

Composition follows execution order: `first_morphism` is applied before `second_morphism`.

An `Activity` records an actual application of a morphism, including its input state, output state, and optional attributes.

### 2. V² — Crystallization

A `Crystallization` is a derived concept obtained by grouping recorded activities according to an explicitly declared observation regime.

The observation regime determines which features of an activity contribute to its semantic signature.

Activities with the same observed signature belong to the same crystallization, even when their unobserved details differ.

Crystallizations retain the identifiers of their contributing activities as provenance.

**V² is a conceptual name for this derived layer. It does not mean applying a morphism twice, computing \(f \circ f\), or searching for fixed points.**

### 3. Logic — Relations

A directed `Relation` connects two crystallizations.

Relations have a type (`kind`) and may carry JSON-compatible attributes.

A `Property` is a context-relative projection derived from relations. It is not treated as an intrinsic attribute of a crystallization.

This layer deliberately remains lightweight. It provides explicit semantic connections without imposing a general ontology or knowledge-graph model.

### 4. Context — Shared space

`Context` declares the observation regime and substrate associated with an interpretation.

`SharedContext` manages the activities, crystallizations, and relations within that context.

The context defines the boundary in which observations and derived concepts are interpreted. Equal vector dimensions alone do not establish semantic equivalence between independently defined coordinate systems.

## Mathematical and semantic scope

The initial implementation uses finite-dimensional real vector spaces and affine maps:

\[
f(x) = Ax + b
\]

The implementation records actual transformation applications. It then derives crystallizations by selecting and comparing declared observations of those activities.

Supported observation keys are:

- `morphism_name`
- `morphism_matrix`
- `morphism_bias`
- `morphism_input_dim`
- `morphism_output_dim`
- `input_state`
- `output_state`
- `attribute:<name>`

For example, `attribute:tool` observes the `tool` attribute of an activity.

An observation regime is explicit and belongs to a context. Changing the regime can change the resulting crystallizations.

Morphon distinguishes between:

- A transformation and an application of that transformation.
- An activity and a concept derived from observed activities.
- A concept and a relation involving that concept.
- A declared observation and an unobserved property.
- A shared context and the underlying coordinate representation.

Crystallization identifiers are derived from the context identity and observed signature. Contributing activity identifiers provide provenance.

The initial release does not claim that a crystallization is a universal semantic truth. It is a deterministic result relative to the selected context, activities, and observation regime.

This release intentionally does not implement:

- A general category-theoretic framework.
- A general ontology or knowledge-graph platform.
- Sheaves or continuous manifolds.
- Latent-space alignment.
- Fixed-point or contraction analysis.
- Automatic semantic interpretation of arbitrary natural language.
- LLM integration or model-specific reasoning.

These are outside the scope of the initial kernel.

## Install

```sh
python -m pip install .
```

The package has no third-party runtime dependencies.

The test suite uses Python's standard-library `unittest` module.

Run the tests from the repository root:

```sh
python -m unittest discover -s tests
```

## Python quickstart

The following example records an affine transformation and derives a crystallization from its activity.

```python
from morphon.context import Context, SharedContext
from morphon.primitives import Morphism

# Declare which features of activities are observable.
context = SharedContext(
    Context(
        context_id="session-01",
        observations=(
            "morphism_name",
            "morphism_input_dim",
            "morphism_output_dim",
        ),
    )
)

# Define f(x) = 0.5x + 1.
weathering = Morphism(
    name="weathering",
    matrix=((0.5,),),
    bias=(1.0,),
)

# Record an actual application.
activity = context.perform(
    weathering,
    (10.0,),
    attributes={"tool": "example"},
)

print(activity.output_state)

# Derive concepts from recorded activity.
concepts = context.crystallize()

for concept in concepts:
    print(concept.id)
    print(concept.observations)
    print(concept.activity_ids)

    # Inspect the concept and its provenance.
    print(context.query(concept.id))
```

The output state is the result of applying the transformation:

\[
f(10) = 0.5(10) + 1 = 6
\]

The crystallization is not that numerical output. It is the concept derived from the activity under the context's declared observations.

### Composing transformations

```python
combined = first_morphism >> second_morphism

result = combined.apply((0.25, 0.75))
```

The composition applies the first transformation and then the second.

### Relating crystallizations

```python
context.relate(
    source_id=first_concept.id,
    target_id=second_concept.id,
    kind="supports",
    attributes={"basis": "shared observation"},
)

print(context.properties(first_concept.id))
```

Both endpoints must already exist in the shared context.

## JSON Lines CLI

Morphon provides a local JSON Lines interface.

Run either:

```sh
morphon
```

or:

```sh
python -m morphon.cli
```

The process maintains contexts in memory until EOF. Each input line is one JSON request, and each response is one JSON object on its own line.

### Example session

```sh
printf '%s\n' \
  '{"op":"create_context","context_id":"s","observations":["morphism_name","morphism_input_dim","morphism_output_dim"]}' \
  '{"op":"perform","context_id":"s","morphism":{"name":"settle","matrix":[[0.5]],"bias":[1]},"state":[10],"attributes":{"tool":"example"}}' \
  '{"op":"crystallize","context_id":"s"}' \
  '{"op":"export","context_id":"s"}' \
  | morphon
```

### Supported operations

| Operation | Purpose |
|---|---|
| `create_context` | Creates a context with an explicit observation regime. |
| `perform` | Applies a morphism and records the resulting activity. |
| `crystallize` | Derives concepts from recorded activities. |
| `relate` | Creates a directed, typed relation between crystallizations. |
| `query` | Retrieves a crystallization, its contributing activities, properties, and relations. |
| `export` | Serializes the complete context, activities, and topology. |

The CLI uses JSON-compatible values and rejects non-finite JSON numbers.

Invalid requests produce error responses without terminating the input stream, allowing subsequent requests to be processed.

The CLI is a local subprocess interface. Network RPC, persistent storage, and alternative wire protocols are outside the initial scope.

## Design principles

Morphon is intentionally small.

Its core responsibilities are:

1. Define and compose transformations.
2. Record actual transformation applications.
3. Derive concepts from explicitly observed activity.
4. Preserve provenance.
5. Connect derived concepts through typed relations.
6. Keep interpretation bounded by an explicit shared context.

The implementation favors explicit data structures, deterministic behavior, standard-library functionality, and a small public surface.

It does not assume that every transformation has semantic significance, that every observed pattern represents a universal invariant, or that every relation can be reduced to a numerical similarity.

## Repository layout

```text
morphon/
├── LICENSE
├── README.md
├── pyproject.toml
├── src/
│   └── morphon/
│       ├── __init__.py
│       ├── primitives.py
│       ├── topology.py
│       ├── context.py
│       └── cli.py
└── tests/
    └── test_first_principles.py
```

## Release scope

**Version:** 0.1.0  
**Status:** Initial research and verification kernel

Version 0.1.0 establishes the minimal transformation, activity, crystallization, relation, and context model.

It is not a production knowledge system, autonomous reasoning engine, or security framework.

Future extensions should preserve the independence of the core, avoid mandatory third-party runtime dependencies, and introduce additional mathematical structures only when their semantics and necessity are clearly established.

## License

MIT. See [LICENSE](LICENSE).


## Optional integration: Prime Intellect

Morphon provides an optional adapter for preparing its recorded activities and derived crystallizations as supervised fine-tuning (SFT) training data for workflows using [Prime Intellect](https://github.com/PrimeIntellect-ai).

The integration is deliberately separated from the core library.

- No Prime Intellect SDK dependency.
- No PyTorch or Hugging Face dependency in Morphon's core.
- No model downloads or network calls.
- No GPU or training infrastructure management.
- No changes to the core transformation, activity, crystallization, or relation models.

### Module

The adapter is provided as:

```text
src/morphon/prime_intellect.py
```

It exports the function:

```python
write_training_jsonl
```

The function converts populated `SharedContext` instances into JSON Lines records using the `messages` format.

Each record contains:

- The context's declared observation regime.
- The recorded transformation activities.
- The crystallizations derived by Morphon.
- The activity identifiers contributing to each crystallization.

The adapter uses Morphon's own crystallizations as the supervised targets. It does not invent labels or infer unobserved properties.

### Usage

Import the optional function explicitly:

```python
from morphon.prime_intellect import write_training_jsonl
```

After recording activities and crystallizing the context:

```python
written = write_training_jsonl(
    [context],
    "morphon-training.jsonl",
)

print(f"Exported {written} training records")
```

Multiple contexts can be exported together:

```python
write_training_jsonl(
    contexts,
    "morphon-training.jsonl",
)
```

The destination can be a filesystem path or an already-open text stream.

### Training workflow

The intended workflow is:

1. Record activities in Morphon.
2. Derive crystallizations using the declared observation regime.
3. Export training records using `write_training_jsonl`.
4. Convert the JSON Lines records into a Hugging Face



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

Compatibility means that declared observation requirements are covered.
It does not establish semantic truth or prove that an interpretation
is correct.

The interpreter does not modify activities, morphisms, crystallizations,
or the semantic topology.

No external dependencies are required.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Sequence

from morphon.context import SharedContext
from morphon.primitives import MorphonError


_EVIDENCE_MODES = {
    "observed",
    "expressed",
    "represented",
    "inferred",
}


def _validate_confidence(value: float | None, name: str) -> None:
    if value is None:
        return

    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not isfinite(value)
        or not 0.0 <= value <= 1.0
    ):
        raise MorphonError(
            f"{name} must be a finite number between 0 and 1"
        )


def _validate_source_id(value: str | None, name: str) -> None:
    if value is not None:
        if not isinstance(value, str) or not value.strip():
            raise MorphonError(
                f"{name} must be a non-empty string or None"
            )


@dataclass(frozen=True, slots=True)
class Evidence:
    """A sourced observation available to contextual interpretation.

    Observation names should correspond to declared SharedContext
    observations, for example:

        attribute:substance
        attribute:era
        attribute:practice
        attribute:affect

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

        _validate_source_id(self.source_id, "evidence source_id")

        if not isinstance(self.mode, str) or self.mode not in _EVIDENCE_MODES:
            raise MorphonError(
                f"unsupported evidence mode: {self.mode}"
            )

        _validate_confidence(self.confidence, "evidence confidence")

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

    Affective observations are optional.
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

        if not isinstance(self.mode, str) or self.mode not in _EVIDENCE_MODES:
            raise MorphonError(
                f"unsupported affective observation mode: {self.mode}"
            )

        _validate_source_id(self.source_id, "affective source_id")

        _validate_confidence(
            self.confidence,
            "affective confidence",
        )

        if self.description is not None and not isinstance(
            self.description, str
        ):
            raise MorphonError(
                "affective description must be a string or None"
            )

    def as_evidence(self) -> Evidence:
        """Convert affect into an explicitly sourced observation.

        A context must declare attribute:affect to use this observation
        as a compatibility requirement.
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

    Examples:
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

    @property
    def uncertainty(self) -> str:
        """Explain the remaining interpretive uncertainty."""
        if self.status == "no_match":
            return (
                "No registered context satisfies all declared observation "
                "requirements. The available evidence may be incomplete."
            )

        if self.status == "single_candidate":
            return (
                "One context satisfies the declared observation requirements. "
                "Semantic correctness has not been established."
            )

        return (
            "Multiple contexts satisfy the declared observation "
            "requirements. The interpretation remains ambiguous."
        )


class ContextInterpreter:
    """Interpret evidence against multiple concurrent semantic contexts.

    The interpreter evaluates observation coverage without assuming
    that a single candidate must be correct.

    Affective observations are converted into ordinary sourced evidence
    for compatibility evaluation. Their provenance is also preserved
    separately in the interpretation result.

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
        """Evaluate observation coverage for one context.

        An observation is available when at least one supplied Evidence
        instance has the exact declared observation name and a non-null
        value.

        Values are not semantically classified or compared against
        inferred context expectations. Multiple values for one observation
        therefore establish availability, not agreement.

        This method does not infer missing observations.
        """
        if not isinstance(context, SharedContext):
            raise TypeError(
                "context must be a SharedContext instance"
            )

        evidence = tuple(evidence)

        if any(not isinstance(item, Evidence) for item in evidence):
            raise TypeError(
                "evidence must contain only Evidence instances"
            )

        available = {
            item.observation
            for item in evidence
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

        # Affective evidence participates only through an explicitly
        # declared attribute:affect observation requirement.
        complete_evidence = evidence + tuple(
            observation.as_evidence()
            for observation in affective
        )

        candidates = tuple(
            self.evaluate(context, complete_evidence)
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
