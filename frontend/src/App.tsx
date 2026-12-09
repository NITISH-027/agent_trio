import { useEffect, useState } from "react";
import { Bot } from "lucide-react";
import { AgentWarRoom } from "./components/AgentWarRoom";
import { EventForm } from "./components/EventForm";
import { PlanResults } from "./components/PlanResults";
import { useEventPlannerStream } from "./hooks/useEventPlannerStream";

export function App() {
  const { isLoading, error, trace, plan, startPlanning } =
    useEventPlannerStream();
  const [mode, setMode] = useState<string>("checking...");
  const [prompts, setPrompts] = useState<Record<string, string>>({});

  useEffect(() => {
    fetch("/health")
      .then((res) => res.json())
      .then((data) => setMode(data.mode === "gemini" ? "Gemini Live" : "Demo Mode"))
      .catch(() => setMode("Offline"));

    fetch("/api/prompts")
      .then((res) => res.json())
      .then((data) => setPrompts(data.prompts ?? {}))
      .catch(() => setPrompts({}));
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800/80 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-500 to-rose-500 text-slate-950">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">
                The Agent Trio — AI Event Planner
              </h1>
              <p className="text-xs text-slate-400">
                Mastermind · Workhorse · Devil&apos;s Advocate
              </p>
            </div>
          </div>
          <span className="rounded-full border border-slate-700 bg-slate-900 px-3 py-1 text-xs font-medium text-emerald-300">
            {mode}
          </span>
        </div>
      </header>

      <main className="mx-auto grid max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:grid-cols-12">
        <div className="lg:col-span-4">
          <EventForm isLoading={isLoading} onSubmit={startPlanning} />
          {error && (
            <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-950/40 p-3.5 text-sm text-rose-200">
              {error}
            </div>
          )}
        </div>

        <div className="space-y-6 lg:col-span-8">
          <AgentWarRoom trace={trace} isLoading={isLoading} />
          <PlanResults plan={plan} prompts={prompts} />
        </div>
      </main>
    </div>
  );
}

export default App;
