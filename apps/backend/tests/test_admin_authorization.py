import asyncio
import unittest
from types import SimpleNamespace

from fastapi import HTTPException

from app.modules.auth.dependencies import require_admin
from app.modules.locations.controllers import router as locations_router
from app.modules.models.controllers import router as models_router


class AdminAuthorizationTests(unittest.TestCase):
    def test_admin_is_allowed(self):
        current = (SimpleNamespace(), SimpleNamespace(role="admin"))
        self.assertIs(asyncio.run(require_admin(current)), current)

    def test_non_admin_is_forbidden_without_role_details(self):
        for role in ("guest", "user", "", "unknown"):
            with self.subTest(role=role):
                with self.assertRaises(HTTPException) as raised:
                    asyncio.run(require_admin((SimpleNamespace(), SimpleNamespace(role=role))))
                self.assertEqual(raised.exception.status_code, 403)
                self.assertEqual(raised.exception.detail, "Admin access required")

    def test_admin_routes_have_explicit_admin_dependency(self):
        model_paths = {route.path for route in models_router.routes}
        self.assertEqual(model_paths, {"", "/comparison"})
        for route in models_router.routes:
            dependency_callables = {dependency.call for dependency in route.dependencies}
            self.assertIn(require_admin, dependency_callables)

    def test_guest_facing_location_routes_remain_unprotected(self):
        route = next(route for route in locations_router.routes if route.path == "")
        self.assertNotIn(require_admin, {dependency.call for dependency in route.dependencies})


if __name__ == "__main__":
    unittest.main()
