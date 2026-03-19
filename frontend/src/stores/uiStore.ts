import { create } from "zustand";
import type { DetailTab, Theme, ViewMode } from "../types";

export interface UiState {
  viewMode: ViewMode;
  selectedRegion: string | null;
  selectedResource: string | null;
  sidebarCollapsed: boolean;
  theme: Theme;
  detailPanelOpen: boolean;
  detailPanelTab: DetailTab;
  costOverlayEnabled: boolean;
  securityOverlayEnabled: boolean;
  selectedAccountId: string | null;
  panelSplitRatio: number;
  detailPanelFullscreen: boolean;
  detailPanelCollapsed: boolean;
  regionPanelCollapsed: boolean;
  regionPanelHeight: number;
  searchQuery: string;
  timelineDate: string | null;
  timeTravelPlaying: boolean;
  timeTravelSpeed: 1 | 2 | 5;
  setViewMode: (mode: ViewMode) => void;
  setSelectedRegion: (region: string | null) => void;
  selectResource: (resourceId: string | null) => void;
  clearSelection: () => void;
  toggleSidebar: () => void;
  setTheme: (theme: Theme) => void;
  setDetailPanelTab: (tab: DetailTab) => void;
  toggleCostOverlay: () => void;
  toggleSecurityOverlay: () => void;
  setSelectedAccountId: (accountId: string | null) => void;
  setPanelSplitRatio: (ratio: number) => void;
  openDetailPanel: () => void;
  closeDetailPanel: () => void;
  toggleDetailPanelFullscreen: () => void;
  toggleDetailPanelCollapsed: () => void;
  toggleRegionPanelCollapsed: () => void;
  setRegionPanelHeight: (height: number) => void;
  setSearchQuery: (query: string) => void;
  setTimelineDate: (date: string | null) => void;
  setTimeTravelPlaying: (playing: boolean) => void;
  setTimeTravelSpeed: (speed: 1 | 2 | 5) => void;
  snapToNow: () => void;
}

const savedSplitRatio = (() => {
  try {
    const stored = localStorage.getItem("panoptik-panel-split-ratio");
    if (stored) {
      const val = parseFloat(stored);
      if (val >= 0.3 && val <= 0.8) return val;
    }
  } catch {
    // localStorage unavailable
  }
  return 0.6;
})();

export const useUiStore = create<UiState>((set) => ({
  viewMode: "map",
  selectedRegion: null,
  selectedResource: null,
  sidebarCollapsed: false,
  theme: "dark",
  detailPanelOpen: false,
  detailPanelTab: "metrics",
  costOverlayEnabled: false,
  securityOverlayEnabled: false,
  selectedAccountId: null,
  panelSplitRatio: savedSplitRatio,
  detailPanelFullscreen: false,
  detailPanelCollapsed: false,
  regionPanelCollapsed: false,
  regionPanelHeight: 300,
  searchQuery: "",
  timelineDate: null,
  timeTravelPlaying: false,
  timeTravelSpeed: 1,
  setViewMode: (mode) => set({ viewMode: mode }),
  setSelectedRegion: (region) => set({ selectedRegion: region }),
  selectResource: (resourceId) =>
    set({ selectedResource: resourceId, detailPanelOpen: resourceId !== null }),
  clearSelection: () =>
    set({ selectedRegion: null, selectedResource: null, detailPanelOpen: false }),
  toggleSidebar: () =>
    set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),
  setTheme: (theme) => set({ theme }),
  setDetailPanelTab: (tab) => set({ detailPanelTab: tab }),
  toggleCostOverlay: () =>
    set((state) => ({
      costOverlayEnabled: !state.costOverlayEnabled,
      securityOverlayEnabled: false,
    })),
  toggleSecurityOverlay: () =>
    set((state) => ({
      securityOverlayEnabled: !state.securityOverlayEnabled,
      costOverlayEnabled: false,
    })),
  setSelectedAccountId: (accountId) => set({ selectedAccountId: accountId }),
  setPanelSplitRatio: (ratio) => {
    const clamped = Math.max(0.3, Math.min(0.8, ratio));
    try {
      localStorage.setItem("panoptik-panel-split-ratio", String(clamped));
    } catch {
      // localStorage unavailable
    }
    set({ panelSplitRatio: clamped });
  },
  openDetailPanel: () => set({ detailPanelOpen: true }),
  closeDetailPanel: () => set({ detailPanelOpen: false, detailPanelFullscreen: false }),
  toggleDetailPanelFullscreen: () =>
    set((state) => ({ detailPanelFullscreen: !state.detailPanelFullscreen })),
  toggleDetailPanelCollapsed: () =>
    set((state) => ({ detailPanelCollapsed: !state.detailPanelCollapsed })),
  toggleRegionPanelCollapsed: () =>
    set((state) => ({ regionPanelCollapsed: !state.regionPanelCollapsed })),
  setRegionPanelHeight: (height) =>
    set({ regionPanelHeight: Math.max(48, Math.min(600, height)) }),
  setSearchQuery: (query) => set({ searchQuery: query }),
  setTimelineDate: (date) => set({ timelineDate: date }),
  setTimeTravelPlaying: (playing) => set({ timeTravelPlaying: playing }),
  setTimeTravelSpeed: (speed) => set({ timeTravelSpeed: speed }),
  snapToNow: () => set({ timelineDate: null, timeTravelPlaying: false }),
}));
