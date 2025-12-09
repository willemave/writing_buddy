import { useMutation, useQueryClient } from "@tanstack/react-query";
import { workflowApi, draftsApi } from "@/services/api";
import { useSessionStore } from "@/stores/session-store";
import type { AgentType } from "@/types/api";

export function useWorkflow(sessionId: string | undefined) {
  const queryClient = useQueryClient();
  const { addJob, currentDraft, selectedFeedback, clearFeedbackSelection } =
    useSessionStore();

  // Expand notes
  const expandMutation = useMutation({
    mutationFn: () => {
      if (!sessionId) throw new Error("No session selected");
      return workflowApi.expand({ session_id: sessionId });
    },
    onSuccess: (response) => {
      // Add jobs to active list
      response.job_ids.forEach((jobId) => {
        addJob({
          id: jobId,
          session_id: sessionId!,
          agent_type: "expander",
          status: "pending",
          input_draft_id: null,
          created_at: new Date().toISOString(),
          started_at: null,
          completed_at: null,
          error_message: null,
          retry_count: 0,
        });
      });
    },
  });

  // Critique draft
  const critiqueMutation = useMutation({
    mutationFn: (agentTypes: AgentType[]) => {
      if (!sessionId) throw new Error("No session selected");
      return workflowApi.critique({
        session_id: sessionId,
        draft_id: currentDraft?.id,
        agent_types: agentTypes,
      });
    },
    onSuccess: (response, agentTypes) => {
      // Add jobs to active list
      response.job_ids.forEach((jobId, index) => {
        addJob({
          id: jobId,
          session_id: sessionId!,
          agent_type: agentTypes[index],
          status: "pending",
          input_draft_id: currentDraft?.id || null,
          created_at: new Date().toISOString(),
          started_at: null,
          completed_at: null,
          error_message: null,
          retry_count: 0,
        });
      });
    },
  });

  // Expand and critique
  const expandAndCritiqueMutation = useMutation({
    mutationFn: () => {
      if (!sessionId) throw new Error("No session selected");
      return workflowApi.expandAndCritique({ session_id: sessionId });
    },
    onSuccess: (response) => {
      // First job is expander, rest are critics
      const agentTypes: AgentType[] = [
        "expander",
        "critic_ai",
        "critic_zinsser",
        "critic_strunk",
      ];

      response.job_ids.forEach((jobId, index) => {
        addJob({
          id: jobId,
          session_id: sessionId!,
          agent_type: agentTypes[index],
          status: "pending",
          input_draft_id: null,
          created_at: new Date().toISOString(),
          started_at: null,
          completed_at: null,
          error_message: null,
          retry_count: 0,
        });
      });
    },
  });

  // Iterate with feedback
  const iterateMutation = useMutation({
    mutationFn: () => {
      if (!sessionId || !currentDraft)
        throw new Error("No session or draft selected");
      return workflowApi.iterate({
        session_id: sessionId,
        draft_id: currentDraft.id,
        selected_feedback: Array.from(selectedFeedback),
      });
    },
    onSuccess: (response) => {
      clearFeedbackSelection();

      response.job_ids.forEach((jobId) => {
        addJob({
          id: jobId,
          session_id: sessionId!,
          agent_type: "planner",
          status: "pending",
          input_draft_id: currentDraft?.id || null,
          created_at: new Date().toISOString(),
          started_at: null,
          completed_at: null,
          error_message: null,
          retry_count: 0,
        });
      });
    },
  });

  // Save draft
  const saveDraftMutation = useMutation({
    mutationFn: (content: string) => {
      if (!sessionId) throw new Error("No session selected");
      return draftsApi.create(sessionId, { content, source_type: "user" });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["session", sessionId] });
    },
  });

  return {
    expand: expandMutation.mutate,
    critique: critiqueMutation.mutate,
    expandAndCritique: expandAndCritiqueMutation.mutate,
    iterate: iterateMutation.mutate,
    saveDraft: saveDraftMutation.mutate,
    isLoading:
      expandMutation.isPending ||
      critiqueMutation.isPending ||
      expandAndCritiqueMutation.isPending ||
      iterateMutation.isPending ||
      saveDraftMutation.isPending,
  };
}
