import { describe, expect, it } from "vitest";
import { deserializeViewState, serializeViewState } from "../../lib/deepLinks";

describe("deepLinks", () => {
  it("serializes default state to empty params", () => {
    const params = serializeViewState({ viewMode: "map", detailPanelTab: "metrics" });
    expect(params.toString()).toBe("");
  });

  it("serializes non-default state", () => {
    const params = serializeViewState({
      viewMode: "graph",
      selectedRegion: "us-east-1",
      selectedResource: "i-001",
      detailPanelTab: "security",
      selectedAccountId: "123456789012",
    });
    expect(params.get("view")).toBe("graph");
    expect(params.get("region")).toBe("us-east-1");
    expect(params.get("resource")).toBe("i-001");
    expect(params.get("tab")).toBe("security");
    expect(params.get("account")).toBe("123456789012");
  });

  it("deserializes valid params", () => {
    const params = new URLSearchParams("view=graph&region=us-east-1&resource=i-001&tab=security&account=123");
    const state = deserializeViewState(params);
    expect(state.viewMode).toBe("graph");
    expect(state.selectedRegion).toBe("us-east-1");
    expect(state.selectedResource).toBe("i-001");
    expect(state.detailPanelTab).toBe("security");
    expect(state.selectedAccountId).toBe("123");
  });

  it("ignores invalid view mode", () => {
    const params = new URLSearchParams("view=invalid");
    const state = deserializeViewState(params);
    expect(state.viewMode).toBeUndefined();
  });

  it("ignores invalid tab", () => {
    const params = new URLSearchParams("tab=invalid");
    const state = deserializeViewState(params);
    expect(state.detailPanelTab).toBeUndefined();
  });

  it("handles empty params", () => {
    const params = new URLSearchParams("");
    const state = deserializeViewState(params);
    expect(state.viewMode).toBeUndefined();
    expect(state.selectedRegion).toBeUndefined();
    expect(state.selectedResource).toBeUndefined();
  });

  it("roundtrips correctly", () => {
    const original = {
      viewMode: "split" as const,
      selectedRegion: "eu-west-1",
      selectedResource: "bucket-1",
      detailPanelTab: "blast-radius" as const,
      selectedAccountId: "999",
    };
    const params = serializeViewState(original);
    const restored = deserializeViewState(params);
    expect(restored.viewMode).toBe(original.viewMode);
    expect(restored.selectedRegion).toBe(original.selectedRegion);
    expect(restored.selectedResource).toBe(original.selectedResource);
    expect(restored.detailPanelTab).toBe(original.detailPanelTab);
    expect(restored.selectedAccountId).toBe(original.selectedAccountId);
  });
});
