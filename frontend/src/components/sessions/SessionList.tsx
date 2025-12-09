import { useQuery } from "@tanstack/react-query";
import { Plus, FileText, Archive } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { sessionsApi } from "@/services/api";
import { useSessionStore } from "@/stores/session-store";
import { formatRelativeTime, truncateText } from "@/lib/utils";
import type { Session } from "@/types/api";
import { cn } from "@/lib/utils";

interface SessionListProps {
  onCreateSession: () => void;
  onSelectSession: (sessionId: string) => void;
}

export function SessionList({
  onCreateSession,
  onSelectSession,
}: SessionListProps) {
  const { currentSession, setSessions, setSessionsLoading } = useSessionStore();

  const { data, isLoading, error } = useQuery({
    queryKey: ["sessions"],
    queryFn: () => sessionsApi.list({ limit: 50 }),
    staleTime: 30000,
  });

  // Update store when data changes
  if (data?.sessions) {
    setSessions(data.sessions);
  }
  setSessionsLoading(isLoading);

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-border">
        <div className="flex items-center justify-between mb-2">
          <h2 className="font-semibold text-lg">Sessions</h2>
          <Button size="sm" onClick={onCreateSession}>
            <Plus className="h-4 w-4 mr-1" />
            New
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          {data?.total ?? 0} writing sessions
        </p>
      </div>

      {/* Session List */}
      <ScrollArea className="flex-1">
        <div className="p-2">
          {isLoading && (
            <div className="text-center py-8 text-muted-foreground">
              Loading sessions...
            </div>
          )}

          {error && (
            <div className="text-center py-8 text-destructive">
              Failed to load sessions
            </div>
          )}

          {data?.sessions.length === 0 && (
            <div className="text-center py-8 text-muted-foreground">
              <FileText className="h-8 w-8 mx-auto mb-2 opacity-50" />
              <p>No sessions yet</p>
              <p className="text-xs mt-1">Create your first writing session</p>
            </div>
          )}

          {data?.sessions.map((session) => (
            <SessionItem
              key={session.id}
              session={session}
              isSelected={currentSession?.id === session.id}
              onClick={() => onSelectSession(session.id)}
            />
          ))}
        </div>
      </ScrollArea>
    </div>
  );
}

interface SessionItemProps {
  session: Session;
  isSelected: boolean;
  onClick: () => void;
}

function SessionItem({ session, isSelected, onClick }: SessionItemProps) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "w-full text-left p-3 rounded-lg mb-1 transition-colors",
        "hover:bg-accent",
        isSelected && "bg-accent"
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <h3 className="font-medium text-sm truncate">{session.title}</h3>
          {session.description && (
            <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">
              {truncateText(session.description, 60)}
            </p>
          )}
        </div>
        {session.status === "archived" && (
          <Archive className="h-3 w-3 text-muted-foreground flex-shrink-0" />
        )}
      </div>
      <div className="flex items-center gap-2 mt-2">
        <Badge
          variant={session.content_type === "notes" ? "secondary" : "outline"}
          className="text-xs"
        >
          {session.content_type === "notes" ? "Notes" : "Existing"}
        </Badge>
        <span className="text-xs text-muted-foreground">
          {formatRelativeTime(session.updated_at)}
        </span>
      </div>
    </button>
  );
}
