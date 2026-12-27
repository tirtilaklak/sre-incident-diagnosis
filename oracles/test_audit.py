"""Offline tests of cohort accounting, factory resolution, and published outputs."""

import ast
import csv
import json
import unittest

from audit import CURRENT, ROOT, V1, Source, build, counts, get_cohort, registry, summarize
from rubric import BOTH, F17, F22


def table(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class TableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = table("v1.csv")
        cls.now = table("current.csv")
        cls.current = {r["problem_id"]: r for r in cls.now}

    def test_scope(self):
        ids = get_cohort()
        self.assertEqual([r["problem_id"] for r in self.old], ids)
        self.assertEqual(len(self.current), len(self.now))
        self.assertEqual(len(self.current), 99)
        self.assertEqual(sum(r["status"] == "retired" for r in self.now), 20)
        lite = [r for r in self.now if r["lite_ref"]]
        self.assertEqual(len(lite), 17)
        self.assertEqual(sum(r["problem_id"] in ids for r in lite), 8)
        self.assertTrue(all(r["status"] == "active" for r in lite))
        self.assertTrue(all(r["group"] or r["lite_ref"] for r in self.now))

    def test_counts_and_summary(self):
        expected = json.loads((ROOT / "summary.json").read_text())
        self.assertEqual(summarize(self.old, self.now), expected)
        self.assertEqual(counts(self.old)["plain_MitigationOracle"], 34)
        self.assertEqual(counts(self.old)["plain_AlertOracle"], 18)
        self.assertEqual(expected["current_0508_active"]["either_plain"], 31)
        self.assertEqual(expected["current_lite"]["either_plain"], 0)
        self.assertEqual(len(expected["changed_check_names_including_retired_source"]), 11)

    def test_resolution(self):
        rows = self.current
        self.assertEqual(rows["resource_request_too_small"]["owner"], "ResourceRequest")
        self.assertEqual(rows["latent_sector_error"]["owner"], "MongoStorageFault")
        self.assertEqual(rows["silent_data_corruption"]["checks"], "AlertOracle")
        self.assertEqual(rows["wrong_service_selector_hotel_reservation"]["checks"], "ServiceEndpointMitigationOracle")
        self.assertEqual(rows["unschedulable_incorrect_port_assignment"]["checks"], BOTH)
        self.assertEqual(rows["incorrect_port_assignment"]["checks"], "IncorrectPortAssignmentMitigationOracle")
        self.assertEqual(rows["trainticket_f17_nested_sql_select_clause_error"]["checks"], F17)
        f22 = rows["trainticket_f22_sql_column_name_mismatch_error"]
        self.assertEqual(f22["checks"], F22)
        self.assertIn("/oracles/mitigation.py#", f22["evaluate"].split("|")[1])
        self.assertNotEqual(rows["duplicate_pvc_mounts_social_network"]["assignment"],
                            rows["duplicate_pvc_mounts_hotel_reservation"]["assignment"])

    def test_provenance(self):
        for row in self.old + self.now:
            self.assertEqual(bool(row["retirement"]), row["status"] == "retired")
            self.assertEqual(row["registry_commit"], V1 if row["retirement"] else row["commit"])
            self.assertEqual(len(row["checks"].split("|")), len(row["evaluate"].split("|")))
            for column in ("assignment", "injection", "evaluate", "registry"):
                self.assertIn("#L", row[column])
            self.assertTrue(row["observes"])
        for pid in ("faulty_image_correlated", "update_incompatible_correlated"):
            self.assertEqual(self.current[pid]["proposal"], "restore_14_images")
            self.assertEqual(self.current[pid]["restart_alone"], "persists")

    def test_parser_rejects_ambiguity(self):
        for txt in ['{"p": P, "p": Q}', '{"p": P, **DYNAMIC}']:
            with self.assertRaises(ValueError):
                registry(ast.parse("self.PROBLEM_REGISTRY = " + txt))


CACHE = ROOT / ".source"


@unittest.skipUnless(all((CACHE / (s + ".tar.gz")).exists() for s in (CURRENT, V1)), "Fetch pinned sources first")
class SourceTests(unittest.TestCase):
    def test_rebuild(self):
        old, now = build(CACHE)
        self.assertEqual(old, table("v1.csv"))
        self.assertEqual(now, table("current.csv"))

    def test_image_pair(self):
        for sha in (V1, CURRENT):
            s = Source(CACHE / (sha + ".tar.gz"), sha)
            targets = []
            for name in ("faulty_image_correlated", "update_incompatible_correlated"):
                path = f"sregym/conductor/problems/{name}.py"
                values = [ast.literal_eval(n.value) for n in ast.walk(s.tree(path)) if isinstance(n, ast.Assign)
                          and ast.unparse(n.targets[0]) == "self.faulty_service"]
                self.assertEqual(len(values), 1)
                targets.append(set(values[0]))
            self.assertEqual([len(xs) for xs in targets], [8, 6])
            self.assertFalse(targets[0] & targets[1])


if __name__ == "__main__":
    unittest.main()
