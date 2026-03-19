import type { ReactNode } from "react";
import { useLocation } from "react-router-dom";
import { cn } from "../../lib/utils";

interface MainContentProps {
  children: ReactNode;
}

export function MainContent({ children }: MainContentProps) {
  const location = useLocation();
  const isDashboard =
    location.pathname === "/" || location.pathname.startsWith("/region/");

  return (
    <main
      className={cn(
        "flex-1 overflow-hidden",
        isDashboard ? "p-0" : "overflow-auto p-6",
      )}
    >
      {children}
    </main>
  );
}
