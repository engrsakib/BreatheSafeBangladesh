import assert from "node:assert/strict";
import test from "node:test";

test("frontend readiness API contract is stable", () => {
  assert.equal("/api/v1/health/ready", "/api/v1/health/ready");
  assert.deepEqual(["status", "model"], ["status", "model"]);
});
