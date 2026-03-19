import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, beforeEach } from "vitest";
import { TimelineSlider } from "../../../components/map/TimelineSlider";
import { useUiStore } from "../../../stores/uiStore";

describe("TimelineSlider", () => {
  beforeEach(() => {
    useUiStore.setState({
      timelineDate: null,
      timeTravelPlaying: false,
      timeTravelSpeed: 1,
    });
  });

  it("renders with LIVE label when no date is set", () => {
    render(<TimelineSlider />);
    expect(screen.getByTestId("timeline-slider")).toBeInTheDocument();
    expect(screen.getByTestId("time-travel-date")).toHaveTextContent("LIVE");
  });

  it("shows date when timeline date is set", () => {
    useUiStore.setState({ timelineDate: "2026-03-01" });
    render(<TimelineSlider />);
    expect(screen.getByTestId("time-travel-date")).toHaveTextContent("2026-03-01");
  });

  it("shows NOW button when not live", () => {
    useUiStore.setState({ timelineDate: "2026-03-01" });
    render(<TimelineSlider />);
    expect(screen.getByTestId("time-travel-now")).toBeInTheDocument();
  });

  it("does not show NOW button when live", () => {
    render(<TimelineSlider />);
    expect(screen.queryByTestId("time-travel-now")).not.toBeInTheDocument();
  });

  it("snaps to now when NOW button clicked", () => {
    useUiStore.setState({ timelineDate: "2026-03-01" });
    render(<TimelineSlider />);
    fireEvent.click(screen.getByTestId("time-travel-now"));
    expect(useUiStore.getState().timelineDate).toBeNull();
    expect(useUiStore.getState().timeTravelPlaying).toBe(false);
  });

  it("cycles speed on speed button click", () => {
    render(<TimelineSlider />);
    const speedBtn = screen.getByTestId("time-travel-speed");
    expect(speedBtn).toHaveTextContent("1x");
    fireEvent.click(speedBtn);
    expect(useUiStore.getState().timeTravelSpeed).toBe(2);
    fireEvent.click(speedBtn);
    expect(useUiStore.getState().timeTravelSpeed).toBe(5);
    fireEvent.click(speedBtn);
    expect(useUiStore.getState().timeTravelSpeed).toBe(1);
  });

  it("starts playing on play button click", () => {
    render(<TimelineSlider />);
    fireEvent.click(screen.getByTestId("time-travel-play"));
    expect(useUiStore.getState().timeTravelPlaying).toBe(true);
  });

  it("displays speed value", () => {
    useUiStore.setState({ timeTravelSpeed: 5 });
    render(<TimelineSlider />);
    expect(screen.getByTestId("time-travel-speed")).toHaveTextContent("5x");
  });

  it("updates date when slider is moved", () => {
    render(<TimelineSlider />);
    const slider = screen.getByTestId("time-travel-range");
    fireEvent.change(slider, { target: { value: "10" } });
    // Should set a date 10 days from start (20 days ago from today)
    expect(useUiStore.getState().timelineDate).not.toBeNull();
  });

  it("returns to live when slider moved to max", () => {
    useUiStore.setState({ timelineDate: "2026-03-01" });
    render(<TimelineSlider />);
    const slider = screen.getByTestId("time-travel-range");
    fireEvent.change(slider, { target: { value: "30" } });
    expect(useUiStore.getState().timelineDate).toBeNull();
  });
});
