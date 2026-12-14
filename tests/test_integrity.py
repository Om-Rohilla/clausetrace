from unittest import TestCase

from scripts.check_release import check_pairs


class ReleaseTest(TestCase):
    def test_pairing(self):
        manifest = {"docs": [1], "keys": ["a"], "arms": ["dense", "graph"]}
        dense = {
            "doc": 1,
            "key": "a",
            "arm": "dense",
            "version": "one",
            "seeds": ["c1"],
        }
        graph = dict(dense, arm="graph")
        self.assertEqual(check_pairs(manifest, [graph, dense]), 1)
        for rows in (
            [dense],
            [dense, dense],
            [dense, dict(graph, arm="other")],
            [dense, dict(graph, seeds=[])],
            [dense, dict(graph, version="two")],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                check_pairs(manifest, rows)
