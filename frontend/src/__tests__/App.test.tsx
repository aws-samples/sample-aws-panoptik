import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "../App";

describe("App", () => {
  it("renders the AWS Panoptik header", async () => {
    render(<App />);
    const heading = await screen.findByText("AWS Panoptik");
    expect(heading).toBeInTheDocument();
  });

  it("renders navigation links", async () => {
    render(<App />);
    const dashboardLinks = await screen.findAllByText("Dashboard");
    const healthLink = await screen.findByText("Health Check");
    // Dashboard appears as both nav link and page heading
    expect(dashboardLinks.length).toBeGreaterThanOrEqual(1);
    expect(healthLink).toBeInTheDocument();
  });
});
