import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { GraphExportButton } from "../../../components/graph/GraphExportButton";

describe("GraphExportButton", () => {
  it("renders export button", () => {
    render(<GraphExportButton getCy={() => null} />);
    expect(screen.getByText("Export")).toBeInTheDocument();
  });

  it("shows dropdown on click", async () => {
    render(<GraphExportButton getCy={() => null} />);
    await userEvent.click(screen.getByText("Export"));
    expect(screen.getByText("PNG")).toBeInTheDocument();
    expect(screen.getByText("SVG")).toBeInTheDocument();
  });
});
