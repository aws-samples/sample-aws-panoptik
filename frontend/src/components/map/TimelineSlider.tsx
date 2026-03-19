import { useCallback, useEffect, useMemo, useRef } from "react";
import { useUiStore } from "../../stores/uiStore";

const DAYS_RANGE = 30;

function formatDate(date: Date): string {
  return date.toISOString().split("T")[0];
}

function daysBetween(a: Date, b: Date): number {
  return Math.round((b.getTime() - a.getTime()) / (86400 * 1000));
}

export function TimelineSlider() {
  const timelineDate = useUiStore((s) => s.timelineDate);
  const playing = useUiStore((s) => s.timeTravelPlaying);
  const speed = useUiStore((s) => s.timeTravelSpeed);
  const setTimelineDate = useUiStore((s) => s.setTimelineDate);
  const setPlaying = useUiStore((s) => s.setTimeTravelPlaying);
  const setSpeed = useUiStore((s) => s.setTimeTravelSpeed);
  const snapToNow = useUiStore((s) => s.snapToNow);

  const today = useMemo(() => {
    const d = new Date();
    d.setHours(0, 0, 0, 0);
    return d;
  }, []);

  const startDate = useMemo(() => {
    const d = new Date(today);
    d.setDate(d.getDate() - DAYS_RANGE);
    return d;
  }, [today]);

  const isLive = timelineDate === null;

  const dayOffset = useMemo(() => {
    if (isLive) return DAYS_RANGE;
    const selected = new Date(timelineDate);
    return Math.max(0, Math.min(DAYS_RANGE, daysBetween(startDate, selected)));
  }, [isLive, timelineDate, startDate]);

  const displayDate = useMemo(() => {
    if (isLive) return formatDate(today);
    return timelineDate;
  }, [isLive, today, timelineDate]);

  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stepForward = useCallback(() => {
    const currentOffset = (() => {
      const tDate = useUiStore.getState().timelineDate;
      if (tDate === null) return DAYS_RANGE;
      const selected = new Date(tDate);
      return Math.max(0, Math.min(DAYS_RANGE, daysBetween(startDate, selected)));
    })();

    if (currentOffset >= DAYS_RANGE) {
      useUiStore.getState().setTimeTravelPlaying(false);
      useUiStore.getState().setTimelineDate(null);
      return;
    }

    const nextOffset = currentOffset + 1;
    const d = new Date(startDate);
    d.setDate(d.getDate() + nextOffset);
    if (nextOffset >= DAYS_RANGE) {
      useUiStore.getState().setTimelineDate(null);
      useUiStore.getState().setTimeTravelPlaying(false);
    } else {
      useUiStore.getState().setTimelineDate(formatDate(d));
    }
  }, [startDate]);

  // Play/pause interval
  useEffect(() => {
    if (playing) {
      const ms = 1000 / speed;
      intervalRef.current = setInterval(stepForward, ms);
    }
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [playing, speed, stepForward]);

  const handleSliderChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const val = Number(e.target.value);
      if (val >= DAYS_RANGE) {
        setTimelineDate(null);
      } else {
        const d = new Date(startDate);
        d.setDate(d.getDate() + val);
        setTimelineDate(formatDate(d));
      }
    },
    [startDate, setTimelineDate],
  );

  const handlePlayPause = useCallback(() => {
    if (playing) {
      setPlaying(false);
    } else {
      // If at "now", start from beginning
      if (isLive) {
        setTimelineDate(formatDate(startDate));
      }
      setPlaying(true);
    }
  }, [playing, isLive, startDate, setPlaying, setTimelineDate]);

  const cycleSpeed = useCallback(() => {
    const speeds: Array<1 | 2 | 5> = [1, 2, 5];
    const idx = speeds.indexOf(speed);
    setSpeed(speeds[(idx + 1) % speeds.length]);
  }, [speed, setSpeed]);

  return (
    <div
      className="flex items-center gap-2 px-4 py-2 border-t border-border bg-background/95 backdrop-blur-sm"
      data-testid="timeline-slider"
    >
      <span className="text-xs text-muted-foreground whitespace-nowrap font-medium">
        Time Travel
      </span>

      {/* Play/Pause */}
      <button
        onClick={handlePlayPause}
        className="flex h-6 w-6 items-center justify-center rounded text-xs text-foreground hover:bg-accent"
        title={playing ? "Pause" : "Play"}
        data-testid="time-travel-play"
      >
        {playing ? "\u23F8" : "\u25B6"}
      </button>

      {/* Speed */}
      <button
        onClick={cycleSpeed}
        className="h-6 rounded px-1.5 text-[10px] font-mono text-muted-foreground hover:bg-accent hover:text-foreground"
        title="Cycle speed"
        data-testid="time-travel-speed"
      >
        {speed}x
      </button>

      {/* Slider */}
      <input
        type="range"
        min={0}
        max={DAYS_RANGE}
        value={dayOffset}
        onChange={handleSliderChange}
        className="flex-1 h-1.5 cursor-pointer"
        data-testid="time-travel-range"
      />

      {/* Date display */}
      <span
        className={`text-xs font-mono whitespace-nowrap ${isLive ? "text-green-500" : "text-amber-400"}`}
        data-testid="time-travel-date"
      >
        {isLive ? "LIVE" : displayDate}
      </span>

      {/* Now snap-back */}
      {!isLive && (
        <button
          onClick={snapToNow}
          className="h-6 rounded bg-green-600 px-2 text-[10px] font-semibold text-white hover:bg-green-500"
          title="Return to live data"
          data-testid="time-travel-now"
        >
          NOW
        </button>
      )}
    </div>
  );
}
