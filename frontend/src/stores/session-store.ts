// Session state management with Zustand

import { create } from "zustand";
import type {
  AgentJob,
  AgentOutput,
  CritiqueResult,
  Draft,
  Session,
  SessionDetail,
} from "@/types/api";

interface SessionState {
  // Current session
  currentSession: SessionDetail | null;
  currentDraft: Draft | null;

  // Sessions list
  sessions: Session[];
  sessionsLoading: boolean;

  // Jobs
  activeJobs: AgentJob[];
  completedJobs: AgentJob[];

  // Outputs (critiques, expanded text, etc.)
  outputs: Map<string, AgentOutput[]>;
  parsedCritiques: Map<string, CritiqueResult>;

  // Selected feedback for iteration
  selectedFeedback: Set<string>;

  // UI state
  isPolling: boolean;
  error: string | null;

  // Actions
  setCurrentSession: (session: SessionDetail | null) => void;
  setCurrentDraft: (draft: Draft | null) => void;
  setSessions: (sessions: Session[]) => void;
  setSessionsLoading: (loading: boolean) => void;
  addSession: (session: Session) => void;
  updateSession: (id: string, updates: Partial<Session>) => void;
  removeSession: (id: string) => void;

  setActiveJobs: (jobs: AgentJob[]) => void;
  addJob: (job: AgentJob) => void;
  updateJob: (id: string, updates: Partial<AgentJob>) => void;
  moveJobToCompleted: (jobId: string) => void;

  setOutputs: (jobId: string, outputs: AgentOutput[]) => void;
  setParsedCritique: (jobId: string, critique: CritiqueResult) => void;

  toggleFeedbackSelection: (feedbackId: string) => void;
  clearFeedbackSelection: () => void;

  setIsPolling: (polling: boolean) => void;
  setError: (error: string | null) => void;
  clearState: () => void;
}

export const useSessionStore = create<SessionState>((set, get) => ({
  // Initial state
  currentSession: null,
  currentDraft: null,
  sessions: [],
  sessionsLoading: false,
  activeJobs: [],
  completedJobs: [],
  outputs: new Map(),
  parsedCritiques: new Map(),
  selectedFeedback: new Set(),
  isPolling: false,
  error: null,

  // Session actions
  setCurrentSession: (session) => {
    set({ currentSession: session });
    if (session) {
      // Set current draft from session
      const currentDraft = session.drafts.find((d) => d.is_current) || null;
      set({ currentDraft });

      // Separate jobs by status
      const activeJobs = session.jobs.filter(
        (j) => j.status === "pending" || j.status === "running"
      );
      const completedJobs = session.jobs.filter(
        (j) => j.status === "completed" || j.status === "failed"
      );
      set({ activeJobs, completedJobs });
    }
  },

  setCurrentDraft: (draft) => set({ currentDraft: draft }),

  setSessions: (sessions) => set({ sessions }),
  setSessionsLoading: (loading) => set({ sessionsLoading: loading }),

  addSession: (session) =>
    set((state) => ({ sessions: [session, ...state.sessions] })),

  updateSession: (id, updates) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.id === id ? { ...s, ...updates } : s
      ),
      currentSession:
        state.currentSession?.id === id
          ? { ...state.currentSession, ...updates }
          : state.currentSession,
    })),

  removeSession: (id) =>
    set((state) => ({
      sessions: state.sessions.filter((s) => s.id !== id),
      currentSession:
        state.currentSession?.id === id ? null : state.currentSession,
    })),

  // Job actions
  setActiveJobs: (jobs) => set({ activeJobs: jobs }),

  addJob: (job) =>
    set((state) => ({
      activeJobs: [...state.activeJobs, job],
    })),

  updateJob: (id, updates) =>
    set((state) => ({
      activeJobs: state.activeJobs.map((j) =>
        j.id === id ? { ...j, ...updates } : j
      ),
      completedJobs: state.completedJobs.map((j) =>
        j.id === id ? { ...j, ...updates } : j
      ),
    })),

  moveJobToCompleted: (jobId) =>
    set((state) => {
      const job = state.activeJobs.find((j) => j.id === jobId);
      if (!job) return state;
      return {
        activeJobs: state.activeJobs.filter((j) => j.id !== jobId),
        completedJobs: [job, ...state.completedJobs],
      };
    }),

  // Output actions
  setOutputs: (jobId, outputs) =>
    set((state) => {
      const newOutputs = new Map(state.outputs);
      newOutputs.set(jobId, outputs);
      return { outputs: newOutputs };
    }),

  setParsedCritique: (jobId, critique) =>
    set((state) => {
      const newCritiques = new Map(state.parsedCritiques);
      newCritiques.set(jobId, critique);
      return { parsedCritiques: newCritiques };
    }),

  // Feedback selection
  toggleFeedbackSelection: (feedbackId) =>
    set((state) => {
      const newSelection = new Set(state.selectedFeedback);
      if (newSelection.has(feedbackId)) {
        newSelection.delete(feedbackId);
      } else {
        newSelection.add(feedbackId);
      }
      return { selectedFeedback: newSelection };
    }),

  clearFeedbackSelection: () => set({ selectedFeedback: new Set() }),

  // UI state
  setIsPolling: (polling) => set({ isPolling: polling }),
  setError: (error) => set({ error }),

  clearState: () =>
    set({
      currentSession: null,
      currentDraft: null,
      activeJobs: [],
      completedJobs: [],
      outputs: new Map(),
      parsedCritiques: new Map(),
      selectedFeedback: new Set(),
      isPolling: false,
      error: null,
    }),
}));
