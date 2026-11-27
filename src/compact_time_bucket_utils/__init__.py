"""Compact time bucket utilities.

Public API re-exported here so callers can do::

    from compact_time_bucket_utils import assign_buckets, Bucket
"""

from .core import (
    Bucket,
    BucketConfig,
    assign_buckets,
    bucket_bounds,
    bucket_index,
    bucket_start,
    make_buckets,
)

__all__ = [
    "Bucket",
    "BucketConfig",
    "assign_buckets",
    "bucket_bounds",
    "bucket_index",
    "bucket_start",
    "make_buckets",
]
