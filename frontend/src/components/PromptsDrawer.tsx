interface PromptsDrawerProps {
  prompts: Record<string, string>;
  onClose: () => void;
}

export function PromptsDrawer({ prompts, onClose }: PromptsDrawerProps) {
  return (
    <div className="trio-card mb-5 rounded-2xl p-5">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-sm font-semibold text-zinc-900">
          Agent Trio System Prompts
        </h2>
        <button
          type="button"
          onClick={onClose}
          className="text-xs font-medium text-zinc-500 hover:text-zinc-900"
        >
          Close
        </button>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        {Object.entries(prompts).map(([role, promptText]) => (
          <div
            key={role}
            className="rounded-xl border border-zinc-200 bg-zinc-50 p-3"
          >
            <div className="mb-1 text-[11px] font-semibold tracking-wider text-zinc-500 uppercase">
              {role.replace(/_/g, " ")}
            </div>
            <pre className="max-h-40 overflow-y-auto whitespace-pre-wrap font-mono text-[11px] text-zinc-700">
              {promptText}
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}
