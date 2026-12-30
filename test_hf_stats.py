import unittest
from unittest.mock import patch

import hf_stats


class HubCounts(unittest.TestCase):
    @staticmethod
    def repos(kind, owner):
        if owner == "tyang816":
            return [{"id": "tyang816/own", "downloadsAllTime": 40, "downloads": 2}]
        if owner == "AI4Protein":
            return [{"id": "AI4Protein/ProSSTX-2048", "downloadsAllTime": 60, "downloads": 3},
                    {"id": "AI4Protein/unlisted", "downloadsAllTime": 90, "downloads": 6}]
        return []

    def test_owner_case_scope_and_deduplication(self):
        extras = ["AI4Protein/ProSSTX-2048", "AI4Protein/prosstx-2048", "tyang816/own"]
        with patch.object(hf_stats, "list_repos", self.repos):
            self.assertEqual(hf_stats.sum_downloads("models", extras, "downloadsAllTime"), 100)
            self.assertEqual(hf_stats.sum_downloads("models", extras, "downloads"), 5)

    def test_missing_repos_do_not_publish_a_partial_total(self):
        with patch.object(hf_stats, "list_repos", self.repos), self.assertRaises(ValueError):
            hf_stats.sum_downloads("datasets", ["AI4Protein/missing"], "downloads")

    def test_lists_are_unique(self):
        for kind in ("hf_models", "hf_datasets", "github_repos"):
            names = hf_stats.read_lines(f"extra_{kind}.txt")
            self.assertEqual(len(names), len({name.casefold() for name in names}))
