"""Forja de efeitos V2: efeitos desenhados no cliente (docs/FORJA_EFEITOS_V2.md, seção 6).

API para os módulos de skill: `from forge.fx.v2 import Fx, ring, disc, smooth, ...`.
"""
from .api import Fx, column, cone, disc, line, point, ring, shape, sources, sphere, spiral, steps, body_skin, strikes  # noqa: F401
from .curves import smooth  # noqa: F401
