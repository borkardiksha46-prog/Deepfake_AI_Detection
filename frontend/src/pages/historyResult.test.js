import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { getResultPresentation, withDisplayResult } from "./historyResult.js";

describe("history result labels", () => {
  it("maps stored classifications to the requested display labels", () => {
    assert.equal(getResultPresentation({ result_status: "completed", label: "real" }).label, "Real Image");
    assert.equal(getResultPresentation({ result_status: "completed", label: "ai_generated" }).label, "AI-Generated Image");
    assert.equal(getResultPresentation({ result_status: "inconclusive", label: "inconclusive" }).label, "Unable to Determine");
    assert.equal(getResultPresentation({ result_status: "no_verdict", label: null }).label, "Unable to Determine");
    assert.equal(getResultPresentation({ analysis_status: "inconclusive", label: "inconclusive" }).label, "Unable to Determine");
    assert.equal(getResultPresentation({ result_status: "completed", label: null }).label, "Unable to Determine");
  });

  it("adds a display label to exports while preserving the original backend classification", () => {
    const record = { result_status: "completed", label: "ai_generated" };
    const exported = withDisplayResult(record);

    assert.equal(exported.label, "ai_generated");
    assert.equal(exported.display_result, "AI-Generated Image");
  });
});
