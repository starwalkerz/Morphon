"""Morphon: a minimal transformation-first semantic kernel."""

from morphon.context import SharedContext
from morphon.primitives import Invariant, Morphism, Property
from morphon.topology import SemanticTopology

__all__ = ["Invariant", "Morphism", "Property", "SemanticTopology", "SharedContext"]
__version__ = "0.1.0"
