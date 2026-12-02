# compact_time_bucket_utils

Group integer timestamps into variable-length, half-open buckets so you can
aggregate events over non-uniform time windows.

```python
from compact_time_bucket_utils import BucketConfig, assign_buckets, make_buckets

# Origin is the inclusive start of the first bucket; widths tile forward from it.
cfg = BucketConfig(origin=1000, widths=(10, 10, 60, 300))

buckets = make_buckets(origin=1000, widths=[10, 10, 60, 300], labels=["a", "b", "c", "d"])
print(buckets[2].start, buckets[2].end)   # 1020 1080

counts = assign_buckets(cfg, [999, 1000, 1009, 1010, 1079, 1080, 2000])
print(counts)  # [[1000, 1009], [1010], [1079], [1080]]
```

## Why this exists

A fixed-width histogram cannot express the shape most aggregation pipelines
actually want: fine resolution for recent events, coarse roll-ups for old
ones. This library keeps the model as small as possible — an integer origin
plus a sequence of positive widths — so the tiling is explicit and the
arithmetic is plain integer addition. The trade-off is that lookups are
linear in the number of buckets. That is deliberate: bucket counts here are
small (tens, not millions), and a linear scan over a tuple of ints is both
faster to start up and easier to reason about than a prefix-sum index that
would need rebuilding on every config change.

## The edge you will hit

Buckets are half-open: `[start, end)`. A timestamp exactly equal to a
bucket's `end` belongs to the *next* bucket, and a timestamp equal to the
whole tiling's end is outside the tiling entirely. `bucket_index` returns
`None` for anything below `origin` or at/above `origin + sum(widths)`;
`assign_buckets` silently drops those timestamps. If you need to know how
many were dropped, call `bucket_index` yourself and count the `None`s.

`BucketConfig` rejects zero or negative widths, and `make_buckets` rejects a
label list whose length does not match the width list. Both checks exist
because the failure mode otherwise is a silently misaligned tiling.

## Exported names

- `Bucket(index, start, end, label="")` — frozen dataclass with `contains(ts)` and `width`.
- `BucketConfig(origin, widths)` — frozen dataclass with `count`, `span`, `end`.
- `make_buckets(origin, widths, labels=None)` — returns `list[Bucket]`.
- `bucket_start(config, index)` — inclusive start; raises `IndexError` when out of range.
- `bucket_bounds(config, index)` — returns `(start, end)`.
- `bucket_index(config, timestamp)` — returns `int | None`.
- `assign_buckets(config, timestamps)` — returns `list[list[int]]`, one list per bucket.

All timestamps and widths are plain integers in whatever unit you choose;
the library never reads the clock.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

