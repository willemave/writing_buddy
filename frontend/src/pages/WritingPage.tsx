import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { FileText, Save } from "lucide-react";
import { ThreePanelLayout } from "@/components/layout/ThreePanelLayout";
import { SessionList } from "@/components/sessions/SessionList";
import { CreateSessionDialog } from "@/components/sessions/CreateSessionDialog";
import { RichTextEditor } from "@/components/editor/RichTextEditor";
import { AgentFeedbackPanel } from "@/components/agents/AgentFeedbackPanel";
import { CritiqueControls } from "@/components/agents/CritiqueControls";
import { Button } from "@/components/ui/button";
import { sessionsApi } from "@/services/api";
import { useSessionStore } from "@/stores/session-store";
import { useJobPolling } from "@/hooks/useJobPolling";
import { useWorkflow } from "@/hooks/useWorkflow";

export function WritingPage() {
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [editorContent, setEditorContent] = useState("");

  const {
    currentSession,
    currentDraft,
    setCurrentSession,
    setCurrentDraft,
    clearState,
  } = useSessionStore();

  // Fetch session details when selected
  const { data: sessionDetail, isLoading: sessionLoading } = useQuery({
    queryKey: ["session", currentSession?.id],
    queryFn: () =>
      currentSession ? sessionsApi.get(currentSession.id) : null,
    enabled: !!currentSession?.id,
  });

  // Update store when session details load
  useEffect(() => {
    if (sessionDetail) {
      setCurrentSession(sessionDetail);

      // Set editor content
      const draft = sessionDetail.drafts.find((d) => d.is_current);
      if (draft) {
        setEditorContent(draft.content);
      } else if (sessionDetail.original_content) {
        setEditorContent(sessionDetail.original_content);
      }
    }
  }, [sessionDetail, setCurrentSession]);

  // Poll for job updates
  useJobPolling(currentSession?.id);

  // Workflow actions
  const { expand, critique, expandAndCritique, iterate, saveDraft, isLoading } =
    useWorkflow(currentSession?.id);

  const handleSelectSession = (sessionId: string) => {
    // Clear previous state
    clearState();

    // Set minimal session to trigger fetch
    setCurrentSession({
      id: sessionId,
      title: "",
      description: null,
      status: "active",
      original_content: null,
      content_type: "notes",
      created_at: "",
      updated_at: "",
      drafts: [],
      jobs: [],
    });
  };

  const handleCreateSession = () => {
    setShowCreateDialog(true);
  };

  const handleSessionCreated = (sessionId: string) => {
    setShowCreateDialog(false);
    handleSelectSession(sessionId);
  };

  const handleSaveDraft = () => {
    if (editorContent.trim()) {
      saveDraft(editorContent);
    }
  };

  const hasNotes = !!currentSession?.original_content;
  const hasDraft = !!currentDraft;

  return (
    <>
      <ThreePanelLayout
        leftPanel={
          <SessionList
            onCreateSession={handleCreateSession}
            onSelectSession={handleSelectSession}
          />
        }
        centerPanel={
          <div className="flex flex-col h-full">
            {/* Controls */}
            {currentSession && (
              <CritiqueControls
                onExpand={() => expand()}
                onCritique={critique}
                onExpandAndCritique={() => expandAndCritique()}
                isLoading={isLoading}
                hasNotes={hasNotes}
                hasDraft={hasDraft}
              />
            )}

            {/* Editor Area */}
            <div className="flex-1 overflow-auto p-4">
              {!currentSession ? (
                <div className="flex flex-col items-center justify-center h-full text-muted-foreground">
                  <FileText className="h-12 w-12 mb-4 opacity-50" />
                  <h2 className="text-lg font-medium">No Session Selected</h2>
                  <p className="text-sm mt-1">
                    Select a session from the left or create a new one
                  </p>
                  <Button className="mt-4" onClick={handleCreateSession}>
                    Create New Session
                  </Button>
                </div>
              ) : sessionLoading ? (
                <div className="flex items-center justify-center h-full text-muted-foreground">
                  Loading session...
                </div>
              ) : (
                <div className="max-w-3xl mx-auto">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <h1 className="text-xl font-semibold">
                        {currentSession.title}
                      </h1>
                      {currentSession.description && (
                        <p className="text-sm text-muted-foreground">
                          {currentSession.description}
                        </p>
                      )}
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleSaveDraft}
                      disabled={isLoading}
                    >
                      <Save className="h-4 w-4 mr-1" />
                      Save Draft
                    </Button>
                  </div>

                  <RichTextEditor
                    content={editorContent}
                    onChange={setEditorContent}
                    placeholder={
                      currentSession.content_type === "notes"
                        ? "Enter your notes or outline here..."
                        : "Your writing appears here..."
                    }
                  />

                  {currentDraft && (
                    <p className="text-xs text-muted-foreground mt-2">
                      Version {currentDraft.version} •{" "}
                      {currentDraft.source_type === "user"
                        ? "User edited"
                        : currentDraft.source_type === "expander"
                          ? "AI expanded"
                          : "AI iteration"}
                    </p>
                  )}
                </div>
              )}
            </div>
          </div>
        }
        rightPanel={
          <AgentFeedbackPanel onIterateWithFeedback={() => iterate()} />
        }
      />

      {/* Create Session Dialog */}
      {showCreateDialog && (
        <CreateSessionDialog
          onClose={() => setShowCreateDialog(false)}
          onCreated={handleSessionCreated}
        />
      )}
    </>
  );
}
