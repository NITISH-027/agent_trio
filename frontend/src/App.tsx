import { Suspense, lazy, useEffect, useState } from "react";
import { EventForm } from "./components/EventForm";
import { useEventPlannerStream } from "./hooks/useEventPlannerStream";
import type { EventBriefInput } from "./types/planner";

const AgentWarRoom = lazy(() =>
  import("./components/AgentWarRoom").then((m) => ({ default: m.AgentWarRoom })),
);
const PlanResults = lazy(() =>
  import("./components/PlanResults").then((m) => ({ default: m.PlanResults })),
);

type ScreenMode = "form" | "working" | "result";

function LoadingShell() {
  return (
    <main className="flex min-h-screen items-center justify-center p-6 text-sm text-zinc-600">
      Loading workspace...
    </main>
  );
}

export function App() {
  const { isLoading, error, trace, plan, startPlanning, reset } =
    useEventPlannerStream();
  const [prompts, setPrompts] = useState<Record<string, string>>({});
  const [isDemoMode, setIsDemoMode] = useState(false);
  const [lastBrief, setLastBrief] = useState<EventBriefInput | null>(null);
  const [viewTrace, setViewTrace] = useState(false);

  useEffect(() => {
    fetch("/health")
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error("Failed"))))
      .then((data) => setIsDemoMode(data.mode === "demo"))
      .catch(() => setIsDemoMode(false));

    fetch("/api/prompts")
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error("Failed"))))
      .then((data) => setPrompts(data.prompts ?? {}))
      .catch(() => setPrompts({}));
  }, []);

  const handleSubmit = (brief: EventBriefInput) => {
    setLastBrief(brief);
    setViewTrace(false);
    void startPlanning(brief);
  };

  const handleRetry = () => {
    if (lastBrief) {
      setViewTrace(false);
      void startPlanning(lastBrief);
    }
  };

  const handleHome = () => {
    setViewTrace(false);
    reset();
  };

  let screen: ScreenMode = "form";
  if (plan && !viewTrace) {
    screen = "result";
  } else if (isLoading || trace.length > 0 || (error && lastBrief)) {
    screen = "working";
  }

  if (screen === "result" && plan) {
    return (
      <Suspense fallback={<LoadingShell />}>
        <PlanResults
          plan={plan}
          prompts={prompts}
          onHome={handleHome}
          onViewTrace={() => setViewTrace(true)}
        />
      </Suspense>
    );
  }

  if (screen === "working") {
    return (
      <Suspense fallback={<LoadingShell />}>
        <AgentWarRoom
          trace={trace}
          plan={plan}
          isLoading={isLoading}
          error={error}
          onHome={handleHome}
          onRetry={handleRetry}
          onViewPlan={plan ? () => setViewTrace(false) : undefined}
        />
      </Suspense>
    );
  }

  return (
    <EventForm
      isLoading={isLoading}
      error={error}
      isDemoMode={isDemoMode}
      onSubmit={handleSubmit}
      onRetry={handleRetry}
    />
  );
}

export default App;
