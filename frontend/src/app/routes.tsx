import { createBrowserRouter } from "react-router-dom";
import { AppShell } from "../components/layout/AppShell";
import { ProtectedRoute } from "../lib/auth/ProtectedRoute";
import { AuthCallbackPage } from "../pages/AuthCallbackPage";
import { DashboardPage } from "../pages/DashboardPage";
import { HealthCheckPage } from "../pages/HealthCheckPage";
import { LoginPage } from "../pages/LoginPage";
import { FinOpsPage } from "../pages/FinOpsPage";
import { CompliancePage } from "../pages/CompliancePage";
import { SecurityDashboardPage } from "../pages/SecurityDashboardPage";
import { IncidentsPage } from "../pages/IncidentsPage";
import { IncidentWarRoomPage } from "../pages/IncidentWarRoomPage";
import { ContainersPage } from "../pages/ContainersPage";
import { ContainerClusterDetailPage } from "../pages/ContainerClusterDetailPage";
import { DriftDashboardPage } from "../pages/DriftDashboardPage";
import { DriftStackDetailPage } from "../pages/DriftStackDetailPage";
import { CapacityPage } from "../pages/CapacityPage";
import { DRPage } from "../pages/DRPage";
import { NetworkPage } from "../pages/NetworkPage";
import { NetworkVpcDetailPage } from "../pages/NetworkVpcDetailPage";

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  { path: "/auth/callback", element: <AuthCallbackPage /> },
  {
    path: "/",
    element: (
      <ProtectedRoute>
        <AppShell />
      </ProtectedRoute>
    ),
    children: [
      { index: true, element: <DashboardPage /> },
      { path: "region/:regionId", element: <DashboardPage /> },
      { path: "incidents", element: <IncidentsPage /> },
      { path: "incidents/:id", element: <IncidentWarRoomPage /> },
      { path: "security", element: <SecurityDashboardPage /> },
      { path: "compliance", element: <CompliancePage /> },
      { path: "finops", element: <FinOpsPage /> },
      { path: "containers", element: <ContainersPage /> },
      { path: "containers/:clusterId", element: <ContainerClusterDetailPage /> },
      { path: "network", element: <NetworkPage /> },
      { path: "network/:vpcId", element: <NetworkVpcDetailPage /> },
      { path: "capacity", element: <CapacityPage /> },
      { path: "dr", element: <DRPage /> },
      { path: "drift", element: <DriftDashboardPage /> },
      { path: "drift/stacks/:stackId", element: <DriftStackDetailPage /> },
      { path: "health", element: <HealthCheckPage /> },
    ],
  },
]);
