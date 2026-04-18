"""Minimal engine compatibility layer for the local radCAD runtime."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Backend(Enum):
    SINGLE_PROCESS = "single_process"


@dataclass
class Engine:
    backend: Backend = Backend.SINGLE_PROCESS
