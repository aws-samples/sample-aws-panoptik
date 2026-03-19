import type { DetailTab, ViewMode } from "../types";

const VIEW_MODES: ViewMode[] = ["map", "graph", "table", "split"];
const DETAIL_TABS: DetailTab[] = [
  "metrics", "logs", "activity", "cost", "security",
  "dependencies", "blast-radius", "history",
];

export interface SerializableViewState {
  viewMode?: ViewMode;
  selectedRegion?: string | null;
  selectedResource?: string | null;
  detailPanelTab?: DetailTab;
  selectedAccountId?: string | null;
}

export function serializeViewState(state: SerializableViewState): URLSearchParams {
  const params = new URLSearchParams();
  if (state.viewMode && state.viewMode !== "map") {
    params.set("view", state.viewMode);
  }
  if (state.selectedRegion) {
    params.set("region", state.selectedRegion);
  }
  if (state.selectedResource) {
    params.set("resource", state.selectedResource);
  }
  if (state.detailPanelTab && state.detailPanelTab !== "metrics") {
    params.set("tab", state.detailPanelTab);
  }
  if (state.selectedAccountId) {
    params.set("account", state.selectedAccountId);
  }
  return params;
}

export function deserializeViewState(params: URLSearchParams): SerializableViewState {
  const state: SerializableViewState = {};

  const view = params.get("view");
  if (view && VIEW_MODES.includes(view as ViewMode)) {
    state.viewMode = view as ViewMode;
  }

  const region = params.get("region");
  if (region) {
    state.selectedRegion = region;
  }

  const resource = params.get("resource");
  if (resource) {
    state.selectedResource = resource;
  }

  const tab = params.get("tab");
  if (tab && DETAIL_TABS.includes(tab as DetailTab)) {
    state.detailPanelTab = tab as DetailTab;
  }

  const account = params.get("account");
  if (account) {
    state.selectedAccountId = account;
  }

  return state;
}
