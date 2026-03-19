import { useEffect } from "react";
import { Outlet } from "react-router-dom";
import { Header } from "./Header";
import { MainContent } from "./MainContent";
import { Sidebar } from "./Sidebar";
import { IncidentBanner } from "../incidents/IncidentBanner";
import { useUiStore } from "../../stores/uiStore";

const MOBILE_BREAKPOINT = 375;

export function AppShell() {
  const toggleSidebar = useUiStore((s) => s.toggleSidebar);

  useEffect(() => {
    if (typeof window.matchMedia !== "function") return;
    const mql = window.matchMedia(`(max-width: ${MOBILE_BREAKPOINT}px)`);
    const handleChange = (e: MediaQueryListEvent | MediaQueryList) => {
      if (e.matches && !useUiStore.getState().sidebarCollapsed) {
        toggleSidebar();
      }
    };
    handleChange(mql);
    mql.addEventListener("change", handleChange);
    return () => mql.removeEventListener("change", handleChange);
  }, [toggleSidebar]);

  return (
    <div className="flex h-screen flex-col bg-background text-foreground">
      <Header />
      <IncidentBanner />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <MainContent>
          <Outlet />
        </MainContent>
      </div>
    </div>
  );
}
