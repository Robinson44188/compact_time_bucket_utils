import unittest

from compact_time_bucket_utils import (
    Bucket,
    BucketConfig,
    assign_buckets,
    bucket_bounds,
    bucket_index,
    bucket_start,
    make_buckets,
)


class BucketTests(unittest.TestCase):
    def test_contains_is_half_open(self):
        b = Bucket(index=0, start=10, end=20)
        self.assertTrue(b.contains(10))
        self.assertTrue(b.contains(19))
        self.assertFalse(b.contains(20))
        self.assertFalse(b.contains(9))

    def test_width(self):
        self.assertEqual(Bucket(index=0, start=5, end=11).width, 6)

    def test_rejects_inverted_bounds(self):
        with self.assertRaises(ValueError):
            Bucket(index=0, start=10, end=5)

    def test_zero_width_is_allowed_on_bucket_itself(self):
        # A zero-width bucket is legal as a value; it simply contains nothing.
        b = Bucket(index=0, start=7, end=7)
        self.assertFalse(b.contains(7))


class ConfigTests(unittest.TestCase):
    def test_requires_widths(self):
        with self.assertRaises(ValueError):
            BucketConfig(origin=0, widths=())

    def test_rejects_non_positive_width(self):
        with self.assertRaises(ValueError):
            BucketConfig(origin=0, widths=(1, 0, 1))
        with self.assertRaises(ValueError):
            BucketConfig(origin=0, widths=(1, -3))

    def test_span_and_end(self):
        cfg = BucketConfig(origin=100, widths=(2, 3, 5))
        self.assertEqual(cfg.count, 3)
        self.assertEqual(cfg.span, 10)
        self.assertEqual(cfg.end, 110)


class MakeBucketsTests(unittest.TestCase):
    def test_tiles_contiguously(self):
        buckets = make_buckets(origin=0, widths=[2, 3, 5])
        self.assertEqual([(b.start, b.end) for b in buckets],
                         [(0, 2), (2, 5), (5, 10)])
        self.assertEqual([b.index for b in buckets], [0, 1, 2])

    def test_labels_attached(self):
        buckets = make_buckets(origin=10, widths=[1, 1], labels=["a", "b"])
        self.assertEqual([b.label for b in buckets], ["a", "b"])

    def test_default_labels_empty(self):
        buckets = make_buckets(origin=0, widths=[1])
        self.assertEqual(buckets[0].label, "")

    def test_label_length_mismatch(self):
        with self.assertRaises(ValueError):
            make_buckets(origin=0, widths=[1, 2], labels=["only"])


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.cfg = BucketConfig(origin=100, widths=(2, 3, 5))

    def test_bucket_start(self):
        self.assertEqual(bucket_start(self.cfg, 0), 100)
        self.assertEqual(bucket_start(self.cfg, 1), 102)
        self.assertEqual(bucket_start(self.cfg, 2), 105)

    def test_bucket_start_out_of_range(self):
        with self.assertRaises(IndexError):
            bucket_start(self.cfg, 3)
        with self.assertRaises(IndexError):
            bucket_start(self.cfg, -1)

    def test_bucket_bounds(self):
        self.assertEqual(bucket_bounds(self.cfg, 1), (102, 105))
        self.assertEqual(bucket_bounds(self.cfg, 2), (105, 110))

    def test_bucket_index_boundaries(self):
        self.assertEqual(bucket_index(self.cfg, 100), 0)
        self.assertEqual(bucket_index(self.cfg, 101), 0)
        self.assertEqual(bucket_index(self.cfg, 102), 1)
        self.assertEqual(bucket_index(self.cfg, 104), 1)
        self.assertEqual(bucket_index(self.cfg, 105), 2)
        self.assertEqual(bucket_index(self.cfg, 109), 2)

    def test_bucket_index_outside(self):
        self.assertIsNone(bucket_index(self.cfg, 99))
        self.assertIsNone(bucket_index(self.cfg, 110))
        self.assertIsNone(bucket_index(self.cfg, 10_000))


class AssignTests(unittest.TestCase):
    def setUp(self):
        self.cfg = BucketConfig(origin=0, widths=(2, 3, 5))

    def test_groups_by_bucket(self):
        groups = assign_buckets(self.cfg, [0, 1, 2, 4, 5, 9])
        self.assertEqual(groups, [[0, 1], [2, 4], [5, 9]])

    def test_drops_out_of_range(self):
        groups = assign_buckets(self.cfg, [-1, 0, 10, 99])
        self.assertEqual(groups, [[0], [], []])

    def test_empty_input(self):
        groups = assign_buckets(self.cfg, [])
        self.assertEqual(groups, [[], [], []])

    def test_preserves_input_order_within_bucket(self):
        groups = assign_buckets(self.cfg, [1, 0, 9, 5])
        self.assertEqual(groups[0], [1, 0])
        self.assertEqual(groups[2], [9, 5])

    def test_accepts_generator(self):
        groups = assign_buckets(self.cfg, (x for x in [0, 3, 7]))
        self.assertEqual(groups, [[0], [3], [7]])


if __name__ == "__main__":
    unittest.main()
