import { describe, expect, it, beforeEach } from "vitest";
import { useUiStore } from "../../stores/uiStore";

describe("uiStore", () => {
  beforeEach(() => {
    // Reset store to initial state between tests
    useUiStore.setState({
      viewMode: "map",
      selectedRegion: null,
      selectedResource: null,
      sidebarCollapsed: false,
      theme: "dark",
      costOverlayEnabled: false,
      securityOverlayEnabled: false,
      selectedAccountId: null,
      panelSplitRatio: 0.6,
    });
  });

  it("has correct initial state", () => {
    const state = useUiStore.getState();
    expect(state.viewMode).toBe("map");
    expect(state.selectedRegion).toBeNull();
    expect(state.selectedResource).toBeNull();
    expect(state.sidebarCollapsed).toBe(false);
    expect(state.theme).toBe("dark");
  });

  it("sets view mode", () => {
    useUiStore.getState().setViewMode("graph");
    expect(useUiStore.getState().viewMode).toBe("graph");
  });

  it("sets selected region", () => {
    useUiStore.getState().setSelectedRegion("us-east-1");
    expect(useUiStore.getState().selectedRegion).toBe("us-east-1");
  });

  it("clears selected region", () => {
    useUiStore.getState().setSelectedRegion("us-east-1");
    useUiStore.getState().setSelectedRegion(null);
    expect(useUiStore.getState().selectedRegion).toBeNull();
  });

  it("toggles sidebar", () => {
    expect(useUiStore.getState().sidebarCollapsed).toBe(false);
    useUiStore.getState().toggleSidebar();
    expect(useUiStore.getState().sidebarCollapsed).toBe(true);
    useUiStore.getState().toggleSidebar();
    expect(useUiStore.getState().sidebarCollapsed).toBe(false);
  });

  it("sets theme", () => {
    useUiStore.getState().setTheme("light");
    expect(useUiStore.getState().theme).toBe("light");
  });

  it("selects a resource", () => {
    useUiStore.getState().selectResource("i-abc001");
    expect(useUiStore.getState().selectedResource).toBe("i-abc001");
  });

  it("clears all selections", () => {
    useUiStore.getState().setSelectedRegion("us-east-1");
    useUiStore.getState().selectResource("i-abc001");
    useUiStore.getState().clearSelection();
    expect(useUiStore.getState().selectedRegion).toBeNull();
    expect(useUiStore.getState().selectedResource).toBeNull();
  });

  it("sets selected account id", () => {
    useUiStore.getState().setSelectedAccountId("123456789012");
    expect(useUiStore.getState().selectedAccountId).toBe("123456789012");
  });

  it("clears account id to null for all accounts", () => {
    useUiStore.getState().setSelectedAccountId("123");
    useUiStore.getState().setSelectedAccountId(null);
    expect(useUiStore.getState().selectedAccountId).toBeNull();
  });

  it("sets panel split ratio with clamping", () => {
    useUiStore.getState().setPanelSplitRatio(0.5);
    expect(useUiStore.getState().panelSplitRatio).toBe(0.5);

    // Test min clamping
    useUiStore.getState().setPanelSplitRatio(0.1);
    expect(useUiStore.getState().panelSplitRatio).toBe(0.3);

    // Test max clamping
    useUiStore.getState().setPanelSplitRatio(0.95);
    expect(useUiStore.getState().panelSplitRatio).toBe(0.8);
  });

  it("toggles cost overlay and disables security overlay", () => {
    useUiStore.setState({ securityOverlayEnabled: true });
    useUiStore.getState().toggleCostOverlay();
    expect(useUiStore.getState().costOverlayEnabled).toBe(true);
    expect(useUiStore.getState().securityOverlayEnabled).toBe(false);
  });

  it("toggles security overlay and disables cost overlay", () => {
    useUiStore.setState({ costOverlayEnabled: true });
    useUiStore.getState().toggleSecurityOverlay();
    expect(useUiStore.getState().securityOverlayEnabled).toBe(true);
    expect(useUiStore.getState().costOverlayEnabled).toBe(false);
  });

  it("sets time travel playing", () => {
    useUiStore.getState().setTimeTravelPlaying(true);
    expect(useUiStore.getState().timeTravelPlaying).toBe(true);
    useUiStore.getState().setTimeTravelPlaying(false);
    expect(useUiStore.getState().timeTravelPlaying).toBe(false);
  });

  it("sets time travel speed", () => {
    useUiStore.getState().setTimeTravelSpeed(2);
    expect(useUiStore.getState().timeTravelSpeed).toBe(2);
    useUiStore.getState().setTimeTravelSpeed(5);
    expect(useUiStore.getState().timeTravelSpeed).toBe(5);
  });

  it("snapToNow resets date and stops playing", () => {
    useUiStore.setState({
      timelineDate: "2026-03-01",
      timeTravelPlaying: true,
    });
    useUiStore.getState().snapToNow();
    expect(useUiStore.getState().timelineDate).toBeNull();
    expect(useUiStore.getState().timeTravelPlaying).toBe(false);
  });
});
