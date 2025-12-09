import { useState } from "react";
import { Play, Sparkles, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useSessionStore } from "@/stores/session-store";
import type { AgentType } from "@/types/api";

interface CritiqueControlsProps {
  onExpand: () => void;
  onCritique: (agentTypes: AgentType[]) => void;
  onExpandAndCritique: () => void;
  isLoading: boolean;
  hasNotes: boolean;
  hasDraft: boolean;
}

export function CritiqueControls({
  onExpand,
  onCritique,
  onExpandAndCritique,
  isLoading,
  hasNotes,
  hasDraft,
}: CritiqueControlsProps) {
  const { currentSession, activeJobs } = useSessionStore();
  const [selectedAgents, setSelectedAgents] = useState<Set<AgentType>>(
    new Set(["critic_ai", "critic_zinsser", "critic_strunk"])
  );

  const isProcessing = isLoading || activeJobs.length > 0;
  const isNotesMode = currentSession?.content_type === "notes";

  const toggleAgent = (agent: AgentType) => {
    const newSet = new Set(selectedAgents);
    if (newSet.has(agent)) {
      if (newSet.size > 1) {
        newSet.delete(agent);
      }
    } else {
      newSet.add(agent);
    }
    setSelectedAgents(newSet);
  };

  const handleCritique = () => {
    onCritique(Array.from(selectedAgents));
  };

  return (
    <div className="flex items-center gap-3 p-4 bg-muted/30 border-b">
      {/* Agent Selection */}
      <div className="flex items-center gap-1">
        <span className="text-xs text-muted-foreground mr-2">Critics:</span>
        {[
          { id: "critic_ai" as AgentType, label: "AI" },
          { id: "critic_zinsser" as AgentType, label: "Zinsser" },
          { id: "critic_strunk" as AgentType, label: "S&W" },
        ].map((agent) => (
          <Badge
            key={agent.id}
            variant={selectedAgents.has(agent.id) ? "default" : "outline"}
            className="cursor-pointer"
            onClick={() => toggleAgent(agent.id)}
          >
            {agent.label}
          </Badge>
        ))}
      </div>

      <div className="flex-1" />

      {/* Action Buttons */}
      {isNotesMode && hasNotes && !hasDraft && (
        <>
          <Button
            variant="outline"
            size="sm"
            onClick={onExpand}
            disabled={isProcessing}
          >
            <Sparkles className="h-4 w-4 mr-1" />
            Expand Only
          </Button>
          <Button
            size="sm"
            onClick={onExpandAndCritique}
            disabled={isProcessing}
          >
            <Play className="h-4 w-4 mr-1" />
            Expand & Critique
          </Button>
        </>
      )}

      {hasDraft && (
        <Button size="sm" onClick={handleCritique} disabled={isProcessing}>
          <RefreshCw className="h-4 w-4 mr-1" />
          {isProcessing ? "Processing..." : "Critique"}
        </Button>
      )}

      {!isNotesMode && hasNotes && !hasDraft && (
        <Button size="sm" onClick={handleCritique} disabled={isProcessing}>
          <Play className="h-4 w-4 mr-1" />
          Critique Existing
        </Button>
      )}
    </div>
  );
}
