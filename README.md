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
