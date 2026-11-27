"""Group integer timestamps into variable-length buckets.

A bucket is a half-open interval ``[start, end)`` measured in the same
integer unit as the timestamps (seconds, milliseconds, whatever the caller
uses).  Unlike a fixed-width histogram, bucket widths may vary: callers
supply a list of widths and the buckets tile the timeline end to end
starting from an explicit origin.

Why variable widths?  Aggregation windows in practice are not uniform:
recent data wants fine granularity while old data is rolled up coarsely.
Encoding that as a list of widths keeps the arithmetic trivial and lets
callers express any tiling they like.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Iterator, List, Sequence, Tuple

__all__ = [
    "Bucket",
    "BucketConfig",
    "assign_buckets",
    "bucket_bounds",
    "bucket_index",
    "bucket_start",
    "make_buckets",
]


@dataclass(frozen=True)
class Bucket:
    """A half-open interval ``[start, end)`` with a caller-chosen label.

    ``label`` is opaque to this library; it is carried through so that
    callers can name buckets without maintaining a parallel list.
    """

    index: int
    start: int
    end: int
    label: str = ""

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("bucket end must not precede start")

    def contains(self, timestamp: int) -> bool:
        """Return True when ``timestamp`` falls in ``[start, end)``."""
        return self.start <= timestamp < self.end

    @property
    def width(self) -> int:
        return self.end - self.start


@dataclass(frozen=True)
class BucketConfig:
    """Tiling definition: an origin plus a non-empty sequence of widths.

    A width of zero is rejected: it produces an empty interval, which can
    never contain a timestamp and would silently swallow a slot in the
    tiling.  We require at least one bucket for the same reason.
    """

    origin: int
    widths: Tuple[int, ...]

    def __post_init__(self) -> None:
        if not self.widths:
            raise ValueError("at least one bucket width is required")
        for w in self.widths:
            if w <= 0:
                raise ValueError("bucket widths must be positive")

    @property
    def count(self) -> int:
        return len(self.widths)

    @property
    def span(self) -> int:
        """Total length covered by the tiling."""
        return sum(self.widths)

    @property
    def end(self) -> int:
        """Exclusive end of the last bucket (``origin + span``)."""
        return self.origin + self.span



def make_buckets(
    origin: int, widths: Sequence[int], labels: Sequence[str] | None = None
) -> List[Bucket]:
    """Build the concrete bucket list for a tiling.

    ``labels`` is optional; when omitted each bucket gets an empty label.
    When supplied it must match ``widths`` in length, because a mismatched
    label list is almost always a bug at the call site.
    """
    cfg = BucketConfig(origin=origin, widths=tuple(widths))
    if labels is not None and len(labels) != cfg.count:
        raise ValueError("labels length must match widths length")
    out: List[Bucket] = []
    cursor = cfg.origin
    for i, w in enumerate(cfg.widths):
        label = "" if labels is None else labels[i]
        out.append(Bucket(index=i, start=cursor, end=cursor + w, label=label))
        cursor += w
    return out


def bucket_start(config: BucketConfig, index: int) -> int:
    """Return the inclusive start of bucket ``index``.

    Raises ``IndexError`` for out-of-range indices so callers get a clear
    failure rather than silently wrapping into another bucket.
    """
    if index < 0 or index >= config.count:
        raise IndexError("bucket index out of range")
    return config.origin + sum(config.widths[:index])


def bucket_bounds(config: BucketConfig, index: int) -> Tuple[int, int]:
    """Return ``(start, end)`` for bucket ``index``."""
    start = bucket_start(config, index)
    return start, start + config.widths[index]


def bucket_index(config: BucketConfig, timestamp: int) -> int | None:
    """Return the index of the bucket containing ``timestamp``.

    Returns ``None`` when the timestamp falls outside the tiling.  We do
    not clamp: an out-of-range timestamp is a real signal that the caller
    picked the wrong origin or widths, and hiding it would corrupt the
    aggregation.
    """
    if timestamp < config.origin or timestamp >= config.end:
        return None
    cursor = config.origin
    for i, w in enumerate(config.widths):
        nxt = cursor + w
        if cursor <= timestamp < nxt:
            return i
        cursor = nxt
    return None  # unreachable given the range check above


def assign_buckets(
    config: BucketConfig, timestamps: Iterable[int]
) -> List[List[int]]:
    """Group ``timestamps`` into per-bucket lists.

    The result has one list per bucket, in bucket order, so callers can
    zip it with ``make_buckets`` output.  Timestamps outside the tiling
    are dropped; use ``bucket_index`` directly if you need to detect them.
    """
    groups: List[List[int]] = [[] for _ in range(config.count)]
    for ts in timestamps:
        idx = bucket_index(config, ts)
        if idx is not None:
            groups[idx].append(ts)
    return groups
