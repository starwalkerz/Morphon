
"""Morphon: a minimal transformation-first semantic kernel."""

from morphon.context import Context, ContextRouter, SharedContext
from morphon.primitives import (
    Activity,
    Crystallization,
    DimensionError,
    Morphism,
    MorphonError,
    ObservationError,
    Property,
    crystallize,
)
from morphon.topology import Relation, SemanticTopology

__all__ = [
    "Activity",
    "Context",
    "ContextRouter",
    "Crystallization",
    "DimensionError",
    "Morphism",
    "MorphonError",
    "ObservationError",
    "Property",
    "Relation",
    "SemanticTopology",
    "SharedContext",
    "crystallize",
]

__version__ = "0.1.0"
