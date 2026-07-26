# SPDX-License-Identifier: Apache-2.0
"""Detector-neutral evidence evaluation for RoadPatch."""

from .core import (
    EVIDENCE_INVALID_OR_INSUFFICIENT,
    MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED,
    NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN,
    evaluate_bytes,
)

__all__ = [
    "EVIDENCE_INVALID_OR_INSUFFICIENT",
    "MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED",
    "NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN",
    "evaluate_bytes",
]
