import json
import unittest

from nosql_audit import audit

GOOD = {
    "name": "events",
    "capacity_mode": "PROVISIONED",
    "max_read_units": 50,
    "max_write_units": 50,
    "max_storage_in_gbs": 25,
    "ttl_days": 30,
    "retention_required": True,
    "indexes": [{"name": "by_user", "keys": ["userId"]}],
}


def good():
    return json.loads(json.dumps(GOOD))


class TestHandle(unittest.TestCase):
    def test_invalid_json(self):
        self.assertEqual(audit.handle("{")["error"], "invalid JSON")

    def test_non_object(self):
        self.assertEqual(audit.handle("[]")["error"], "document must be a JSON object")

    def test_good_passes(self):
        self.assertEqual(audit.handle(json.dumps(GOOD))["verdict"], "pass")

    def test_sample_file_passes(self):
        with open("samples/table.json", encoding="utf-8") as handle_in:
            self.assertEqual(audit.handle(handle_in.read())["verdict"], "pass")


class TestCapacity(unittest.TestCase):
    def test_unknown_mode(self):
        doc = good()
        doc["capacity_mode"] = "BURST"
        self.assertTrue(any("PROVISIONED or ON_DEMAND" in f for f in audit.audit_document(doc)))

    def test_provisioned_needs_units(self):
        doc = good()
        doc["max_read_units"] = 0
        self.assertTrue(any("positive max_read_units" in f for f in audit.audit_document(doc)))

    def test_provisioned_units_above_threshold(self):
        doc = good()
        doc["max_write_units"] = 5000
        self.assertTrue(any("review threshold" in f for f in audit.audit_document(doc)))

    def test_on_demand_with_units(self):
        doc = good()
        doc["capacity_mode"] = "ON_DEMAND"
        self.assertTrue(any("ignore provisioned units" in f for f in audit.audit_document(doc)))

    def test_on_demand_clean(self):
        doc = good()
        doc["capacity_mode"] = "ON_DEMAND"
        doc["max_read_units"] = 0
        doc["max_write_units"] = 0
        self.assertEqual(audit.audit_document(doc), [])

    def test_bad_storage(self):
        doc = good()
        doc["max_storage_in_gbs"] = -1
        self.assertTrue(any("max_storage_in_gbs" in f for f in audit.audit_document(doc)))


class TestLifecycle(unittest.TestCase):
    def test_retention_required_without_ttl(self):
        doc = good()
        doc["ttl_days"] = None
        self.assertTrue(any("rows never expire" in f for f in audit.audit_document(doc)))

    def test_ttl_not_integer(self):
        doc = good()
        doc["ttl_days"] = "30"
        self.assertTrue(any("integer number of days" in f for f in audit.audit_document(doc)))

    def test_ttl_below_one(self):
        doc = good()
        doc["ttl_days"] = 0
        self.assertTrue(any("below 1" in f for f in audit.audit_document(doc)))

    def test_ttl_too_long(self):
        doc = good()
        doc["ttl_days"] = 4000
        self.assertTrue(any("close to keeping rows forever" in f for f in audit.audit_document(doc)))

    def test_auto_reclaim_without_ttl(self):
        doc = good()
        doc["ttl_days"] = None
        doc["retention_required"] = False
        doc["is_auto_reclaimable"] = True
        self.assertTrue(any("nothing becomes reclaimable" in f for f in audit.audit_document(doc)))


class TestIndexes(unittest.TestCase):
    def test_not_a_list(self):
        doc = good()
        doc["indexes"] = "by_user"
        self.assertIn("indexes must be a JSON array", audit.audit_document(doc))

    def test_entry_not_object(self):
        doc = good()
        doc["indexes"] = ["by_user"]
        self.assertIn("every index must be a JSON object", audit.audit_document(doc))

    def test_missing_name(self):
        doc = good()
        doc["indexes"] = [{"keys": ["userId"]}]
        self.assertTrue(any("missing its name" in f for f in audit.audit_document(doc)))

    def test_duplicate_name(self):
        doc = good()
        doc["indexes"] = [{"name": "by_user", "keys": ["a"]}, {"name": "by_user", "keys": ["b"]}]
        self.assertTrue(any("used twice" in f for f in audit.audit_document(doc)))

    def test_missing_keys(self):
        doc = good()
        doc["indexes"] = [{"name": "by_user", "keys": []}]
        self.assertTrue(any("at least one key" in f for f in audit.audit_document(doc)))

    def test_too_many_indexes(self):
        doc = good()
        doc["indexes"] = [{"name": "i%d" % i, "keys": ["k"]} for i in range(6)]
        self.assertTrue(any("review threshold" in f for f in audit.audit_document(doc)))

    def test_no_indexes_key(self):
        doc = good()
        del doc["indexes"]
        self.assertEqual(audit.audit_document(doc), [])


class TestName(unittest.TestCase):
    def test_missing_name(self):
        doc = good()
        del doc["name"]
        self.assertTrue(any("no name" in f for f in audit.audit_document(doc)))


if __name__ == "__main__":
    unittest.main()
