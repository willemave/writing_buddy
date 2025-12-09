import { cn } from "@/lib/utils";
import { ReactNode } from "react";

interface ThreePanelLayoutProps {
  leftPanel: ReactNode;
  centerPanel: ReactNode;
  rightPanel: ReactNode;
  leftWidth?: string;
  rightWidth?: string;
  className?: string;
}

export function ThreePanelLayout({
  leftPanel,
  centerPanel,
  rightPanel,
  leftWidth = "w-64",
  rightWidth = "w-80",
  className,
}: ThreePanelLayoutProps) {
  return (
    <div className={cn("flex h-screen bg-background", className)}>
      {/* Left Panel - Session List */}
      <aside
        className={cn(
          "flex-shrink-0 border-r border-border bg-muted/30",
          leftWidth
        )}
      >
        {leftPanel}
      </aside>

      {/* Center Panel - Editor */}
      <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {centerPanel}
      </main>

      {/* Right Panel - Agent Feedback */}
      <aside
        className={cn(
          "flex-shrink-0 border-l border-border bg-muted/30",
          rightWidth
        )}
      >
        {rightPanel}
      </aside>
    </div>
  );
}
