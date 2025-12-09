import { useCallback, useEffect, useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { jobsApi } from "@/services/api";
import { useSessionStore } from "@/stores/session-store";
import type { CritiqueResult } from "@/types/api";

const POLL_INTERVAL = 2000; // 2 seconds

export function useJobPolling(sessionId: string | undefined) {
  const queryClient = useQueryClient();
  const {
    activeJobs,
    setActiveJobs,
    updateJob,
    moveJobToCompleted,
    setOutputs,
    setParsedCritique,
    setIsPolling,
  } = useSessionStore();

  const pollingRef = useRef<NodeJS.Timeout | null>(null);

  const pollJobs = useCallback(async () => {
    if (!sessionId || activeJobs.length === 0) {
      setIsPolling(false);
      return;
    }

    try {
      const jobIds = activeJobs.map((j) => j.id);
      const status = await jobsApi.checkStatus(sessionId, jobIds);

      // Update each job
      for (const job of status.jobs) {
        const wasActive = activeJobs.find((j) => j.id === job.id);

        if (wasActive) {
          updateJob(job.id, job);

          // If job completed, fetch outputs
          if (job.status === "completed" || job.status === "failed") {
            moveJobToCompleted(job.id);

            if (job.status === "completed") {
              // Fetch outputs
              const outputs = await jobsApi.getOutputs(sessionId, job.id);
              setOutputs(job.id, outputs);

              // Parse critique if applicable
              if (job.agent_type.startsWith("critic")) {
                const critiqueOutput = outputs.find(
                  (o) => o.output_type === "critique"
                );
                if (critiqueOutput) {
                  try {
                    const parsed: CritiqueResult = JSON.parse(
                      critiqueOutput.content
                    );
                    setParsedCritique(job.id, parsed);
                  } catch {
                    // Failed to parse, use fallback
                    setParsedCritique(job.id, {
                      overall_score: 0,
                      summary: critiqueOutput.content,
                      items: [],
                      strengths: [],
                    });
                  }
                }
              }
            }
          }
        }
      }

      // Check if all done
      if (status.all_completed) {
        setIsPolling(false);
        // Refresh session data
        queryClient.invalidateQueries({
          queryKey: ["session", sessionId],
        });
      }
    } catch (error) {
      console.error("Polling error:", error);
    }
  }, [
    sessionId,
    activeJobs,
    updateJob,
    moveJobToCompleted,
    setOutputs,
    setParsedCritique,
    setIsPolling,
    queryClient,
  ]);

  // Start/stop polling based on active jobs
  useEffect(() => {
    if (activeJobs.length > 0 && sessionId) {
      setIsPolling(true);
      pollingRef.current = setInterval(pollJobs, POLL_INTERVAL);

      // Initial poll
      pollJobs();
    }

    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
        pollingRef.current = null;
      }
    };
  }, [activeJobs.length, sessionId, pollJobs, setIsPolling]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
      }
    };
  }, []);
}
