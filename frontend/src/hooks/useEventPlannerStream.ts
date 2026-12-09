import { useCallback, useEffect, useRef, useState } from "react";
import type {
  AgentTraceEvent,
  EventBriefInput,
  EventPlanResponse,
} from "../types/planner";

interface StreamState {
  isLoading: boolean;
  error: string | null;
  trace: AgentTraceEvent[];
  plan: EventPlanResponse | null;
}

export function useEventPlannerStream() {
  const [state, setState] = useState<StreamState>({
    isLoading: false,
    error: null,
    trace: [],
    plan: null,
  });
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => abortRef.current?.abort();
  }, []);

  const startPlanning = useCallback(async (brief: EventBriefInput) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setState({ isLoading: true, error: null, trace: [], plan: null });

    try {
      const response = await fetch("/api/plan/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(brief),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        const problem = await response.json().catch(() => null);
        const detail = problem?.detail ?? `Request failed (${response.status})`;
        throw new Error(detail);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() ?? "";

        for (const block of blocks) {
          handleSseBlock(block, setState);
        }
      }
      if (buffer.trim()) {
        handleSseBlock(buffer, setState);
      }
    } catch (err) {
      if ((err as Error).name === "AbortError") return;
      setState((prev) => ({
        ...prev,
        isLoading: false,
        error: err instanceof Error ? err.message : "Unexpected planning error",
      }));
    }
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    setState({ isLoading: false, error: null, trace: [], plan: null });
  }, []);

  return { ...state, startPlanning, reset };
}

function handleSseBlock(
  block: string,
  setState: React.Dispatch<React.SetStateAction<StreamState>>,
): void {
  const lines = block.split("\n");
  let eventName = "message";
  let dataText = "";

  for (const line of lines) {
    if (line.startsWith("event:")) {
      eventName = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataText += line.slice(5).trim();
    }
  }

  if (!dataText) return;
  let parsed: unknown;
  try {
    parsed = JSON.parse(dataText);
  } catch {
    throw new Error(`Malformed SSE payload for event '${eventName}'`);
  }

  if (eventName === "trace") {
    setState((prev) => ({
      ...prev,
      trace: [...prev.trace, parsed as AgentTraceEvent],
    }));
  } else if (eventName === "complete") {
    setState((prev) => ({
      ...prev,
      isLoading: false,
      plan: parsed as EventPlanResponse,
    }));
  } else if (eventName === "error") {
    const errPayload = parsed as { detail?: string };
    setState((prev) => ({
      ...prev,
      isLoading: false,
      error: errPayload.detail ?? "Agent pipeline failed",
    }));
  }
}
