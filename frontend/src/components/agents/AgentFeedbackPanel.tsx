import { useMemo } from "react";
import { CheckCircle, XCircle, Loader2, AlertTriangle } from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useSessionStore } from "@/stores/session-store";
import {
  cn,
  getAgentDisplayName,
  getSeverityColor,
  getStatusColor,
} from "@/lib/utils";
import type { AgentJob, CritiqueItem, CritiqueResult } from "@/types/api";

interface AgentFeedbackPanelProps {
  onIterateWithFeedback: () => void;
}

export function AgentFeedbackPanel({
  onIterateWithFeedback,
}: AgentFeedbackPanelProps) {
  const {
    activeJobs,
    completedJobs,
    parsedCritiques,
    selectedFeedback,
    toggleFeedbackSelection,
    clearFeedbackSelection,
  } = useSessionStore();

  const hasActiveJobs = activeJobs.length > 0;
  const hasCritiques = parsedCritiques.size > 0;

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b">
        <h2 className="font-semibold text-lg">Agent Feedback</h2>
        <p className="text-xs text-muted-foreground mt-1">
          {hasActiveJobs
            ? `${activeJobs.length} job(s) running...`
            : hasCritiques
              ? "Review feedback and select items to address"
              : "Run critique to get feedback"}
        </p>
      </div>

      {/* Content */}
      <ScrollArea className="flex-1">
        <div className="p-4">
          {/* Active Jobs */}
          {hasActiveJobs && (
            <div className="mb-6">
              <h3 className="text-sm font-medium mb-3">Running Jobs</h3>
              <div className="space-y-2">
                {activeJobs.map((job) => (
                  <JobStatusCard key={job.id} job={job} />
                ))}
              </div>
            </div>
          )}

          {/* Critiques */}
          {hasCritiques && (
            <Tabs defaultValue="all" className="w-full">
              <TabsList className="w-full mb-4">
                <TabsTrigger value="all" className="flex-1">
                  All
                </TabsTrigger>
                <TabsTrigger value="ai" className="flex-1">
                  AI
                </TabsTrigger>
                <TabsTrigger value="zinsser" className="flex-1">
                  Zinsser
                </TabsTrigger>
                <TabsTrigger value="strunk" className="flex-1">
                  S&W
                </TabsTrigger>
              </TabsList>

              <TabsContent value="all">
                {Array.from(parsedCritiques.entries()).map(
                  ([jobId, critique]) => (
                    <CritiqueCard
                      key={jobId}
                      jobId={jobId}
                      critique={critique}
                      selectedFeedback={selectedFeedback}
                      onToggleItem={toggleFeedbackSelection}
                    />
                  )
                )}
              </TabsContent>

              {["ai", "zinsser", "strunk"].map((type) => (
                <TabsContent key={type} value={type}>
                  {Array.from(parsedCritiques.entries())
                    .filter(([jobId]) => jobId.includes(type))
                    .map(([jobId, critique]) => (
                      <CritiqueCard
                        key={jobId}
                        jobId={jobId}
                        critique={critique}
                        selectedFeedback={selectedFeedback}
                        onToggleItem={toggleFeedbackSelection}
                      />
                    ))}
                </TabsContent>
              ))}
            </Tabs>
          )}

          {/* Empty State */}
          {!hasActiveJobs && !hasCritiques && (
            <div className="text-center py-12 text-muted-foreground">
              <AlertTriangle className="h-8 w-8 mx-auto mb-2 opacity-50" />
              <p>No feedback yet</p>
              <p className="text-xs mt-1">
                Click "Critique" to analyze your writing
              </p>
            </div>
          )}
        </div>
      </ScrollArea>

      {/* Footer - Iterate Button */}
      {selectedFeedback.size > 0 && (
        <div className="p-4 border-t bg-muted/30">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm">
              {selectedFeedback.size} item(s) selected
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={clearFeedbackSelection}
            >
              Clear
            </Button>
          </div>
          <Button className="w-full" onClick={onIterateWithFeedback}>
            Iterate with Selected Feedback
          </Button>
        </div>
      )}
    </div>
  );
}

interface JobStatusCardProps {
  job: AgentJob;
}

function JobStatusCard({ job }: JobStatusCardProps) {
  const statusIcon = useMemo(() => {
    switch (job.status) {
      case "running":
        return <Loader2 className="h-4 w-4 animate-spin text-blue-500" />;
      case "completed":
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case "failed":
        return <XCircle className="h-4 w-4 text-red-500" />;
      default:
        return <Loader2 className="h-4 w-4 text-gray-400" />;
    }
  }, [job.status]);

  return (
    <div className="flex items-center gap-3 p-3 rounded-lg bg-muted/50">
      {statusIcon}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium truncate">
          {getAgentDisplayName(job.agent_type)}
        </p>
        <p className="text-xs text-muted-foreground capitalize">{job.status}</p>
      </div>
      <Badge className={getStatusColor(job.status)}>{job.status}</Badge>
    </div>
  );
}

interface CritiqueCardProps {
  jobId: string;
  critique: CritiqueResult;
  selectedFeedback: Set<string>;
  onToggleItem: (id: string) => void;
}

function CritiqueCard({
  jobId,
  critique,
  selectedFeedback,
  onToggleItem,
}: CritiqueCardProps) {
  return (
    <Card className="mb-4">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm">
            Score: {critique.overall_score}/10
          </CardTitle>
        </div>
        <p className="text-xs text-muted-foreground">{critique.summary}</p>
      </CardHeader>
      <CardContent>
        {/* Strengths */}
        {critique.strengths.length > 0 && (
          <div className="mb-3">
            <h4 className="text-xs font-medium text-green-700 mb-1">
              Strengths
            </h4>
            <ul className="text-xs space-y-1">
              {critique.strengths.map((strength, i) => (
                <li key={i} className="text-muted-foreground">
                  • {strength}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Items */}
        <div className="space-y-2">
          {critique.items.map((item, index) => {
            const itemId = `${jobId}-${index}`;
            const isSelected = selectedFeedback.has(itemId);

            return (
              <CritiqueItemCard
                key={itemId}
                item={item}
                isSelected={isSelected}
                onToggle={() => onToggleItem(itemId)}
              />
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

interface CritiqueItemCardProps {
  item: CritiqueItem;
  isSelected: boolean;
  onToggle: () => void;
}

function CritiqueItemCard({
  item,
  isSelected,
  onToggle,
}: CritiqueItemCardProps) {
  return (
    <button
      onClick={onToggle}
      className={cn(
        "w-full text-left p-3 rounded-lg border transition-colors",
        isSelected
          ? "border-primary bg-primary/5"
          : "border-transparent bg-muted/50 hover:bg-muted"
      )}
    >
      <div className="flex items-start gap-2">
        <Badge className={cn("text-xs", getSeverityColor(item.severity))}>
          {item.severity}
        </Badge>
        <Badge variant="outline" className="text-xs">
          {item.category}
        </Badge>
      </div>

      {item.original_text && (
        <p className="text-xs text-muted-foreground mt-2 italic">
          "{item.original_text}"
        </p>
      )}

      <p className="text-sm mt-2">{item.suggestion}</p>

      <p className="text-xs text-muted-foreground mt-1">{item.explanation}</p>
    </button>
  );
}
