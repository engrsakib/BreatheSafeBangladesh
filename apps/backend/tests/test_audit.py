import unittest
from types import SimpleNamespace

from app.modules.auth.audit import add_audit_event


class FakeSession:
    def __init__(self):
        self.items = []

    def add(self, item):
        self.items.append(item)


class AuditTests(unittest.TestCase):
    def test_audit_event_captures_actor_and_safe_resource_details(self):
        db = FakeSession()
        event = add_audit_event(db, SimpleNamespace(id=7), action="location.create", resource_type="location", resource_id=12, details={"city": "Dhaka"})
        self.assertIs(db.items[0], event)
        self.assertEqual(event.actor_user_id, 7)
        self.assertEqual(event.resource_id, "12")
        self.assertEqual(event.details, {"city": "Dhaka"})


if __name__ == "__main__":
    unittest.main()
