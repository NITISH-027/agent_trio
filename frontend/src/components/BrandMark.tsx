import type { ReactNode } from "react";

interface BrandLogoProps {
  size?: "sm" | "md";
}

export function BrandLogo({ size = "sm" }: BrandLogoProps) {
  const dotSize = size === "md" ? "h-5 w-5" : "h-4 w-4";
  const textSize = size === "md" ? "text-base" : "text-sm";
  return (
    <div className="inline-flex items-center gap-2.5">
      <div className="flex items-center -space-x-1.5" aria-hidden="true">
        <span className={`${dotSize} rounded-full bg-violet-300`} />
        <span className={`${dotSize} rounded-full bg-rose-200`} />
        <span className={`${dotSize} rounded-full bg-zinc-800`} />
      </div>
      <span className={`${textSize} font-semibold tracking-tight text-zinc-900`}>
        Agent Trio
      </span>
    </div>
  );
}

interface WorkspaceHeaderProps {
  onHome: () => void;
  rightSlot: ReactNode;
}

export function WorkspaceHeader({ onHome, rightSlot }: WorkspaceHeaderProps) {
  return (
    <header className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-3 px-4 pt-5 pb-3 sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onHome}
          className="inline-flex items-center rounded-lg py-1 transition hover:opacity-80"
        >
          <BrandLogo />
        </button>
        <span className="text-zinc-300">|</span>
        <span className="text-xs font-medium text-zinc-500">Workspace</span>
      </div>
      <div className="flex flex-wrap items-center gap-2">{rightSlot}</div>
    </header>
  );
}
