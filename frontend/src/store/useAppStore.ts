import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { Project } from '@/services/api';
import { STORAGE_KEYS, MAX_RECENT_PROJECTS } from '@/constants';

// ── Types ────────────────────────────────────────────────────────────────────
export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  project?: Project;
}

export interface Notification {
  id: string;
  type: 'success' | 'error' | 'info' | 'warning';
  title: string;
  message?: string;
  duration?: number;
}

interface AppState {
  // ── UI State ─────────────────────────────────────────────────────────────
  sidebarOpen: boolean;
  activeTab: 'editor' | 'preview';
  previewDevice: 'desktop' | 'tablet' | 'mobile';
  isLoading: boolean;
  loadingMessage: string;

  // ── Generation ────────────────────────────────────────────────────────────
  currentPrompt: string;
  selectedProjectType: string;
  currentProject: Project | null;
  selectedFile: string | null;
  generationTimeMs: number;

  // ── Chat ──────────────────────────────────────────────────────────────────
  chatMessages: ChatMessage[];

  // ── Projects ──────────────────────────────────────────────────────────────
  recentProjects: Project[];

  // ── Notifications ─────────────────────────────────────────────────────────
  notifications: Notification[];

  // ── Settings ──────────────────────────────────────────────────────────────
  aiProvider: string;
  theme: 'dark' | 'light';

  // ── Actions ───────────────────────────────────────────────────────────────
  setSidebarOpen:        (open: boolean) => void;
  setActiveTab:          (tab: 'editor' | 'preview') => void;
  setPreviewDevice:      (device: 'desktop' | 'tablet' | 'mobile') => void;
  setLoading:            (loading: boolean, message?: string) => void;
  setCurrentPrompt:      (prompt: string) => void;
  setSelectedProjectType:(type: string) => void;
  setCurrentProject:     (project: Project | null) => void;
  setSelectedFile:       (path: string | null) => void;
  setGenerationTime:     (ms: number) => void;
  addChatMessage:        (msg: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
  clearChat:             () => void;
  addRecentProject:      (project: Project) => void;
  clearProject:          () => void;
  updateFileContent:     (path: string, content: string) => void;
  addNotification:       (n: Omit<Notification, 'id'>) => void;
  removeNotification:    (id: string) => void;
  setAiProvider:         (provider: string) => void;
  setTheme:              (theme: 'dark' | 'light') => void;
}

// ── Store ────────────────────────────────────────────────────────────────────
export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      // Defaults
      sidebarOpen:         true,
      activeTab:           'editor',
      previewDevice:       'desktop',
      isLoading:           false,
      loadingMessage:      '',
      currentPrompt:       '',
      selectedProjectType: 'html',
      currentProject:      null,
      selectedFile:        null,
      generationTimeMs:    0,
      chatMessages:        [],
      recentProjects:      [],
      notifications:       [],
      aiProvider:          'mock',
      theme:               'dark',

      // ── UI Actions ──────────────────────────────────────────────────────
      setSidebarOpen:   (open)    => set({ sidebarOpen: open }),
      setActiveTab:     (tab)     => set({ activeTab: tab }),
      setPreviewDevice: (device)  => set({ previewDevice: device }),
      setLoading: (loading, message = '') =>
        set({ isLoading: loading, loadingMessage: message }),

      // ── Generation ──────────────────────────────────────────────────────
      setCurrentPrompt:       (prompt) => set({ currentPrompt: prompt }),
      setSelectedProjectType: (type)   => set({ selectedProjectType: type }),
      setCurrentProject:      (project) => set({ currentProject: project, selectedFile: project?.files[0]?.path ?? null }),
      setSelectedFile:        (path)   => set({ selectedFile: path }),
      setGenerationTime:      (ms)     => set({ generationTimeMs: ms }),

      // ── Chat ────────────────────────────────────────────────────────────
      addChatMessage: (msg) => set((state) => ({
        chatMessages: [
          ...state.chatMessages,
          { ...msg, id: crypto.randomUUID(), timestamp: new Date() },
        ],
      })),
      clearChat: () => set({ chatMessages: [] }),

      // ── Projects ────────────────────────────────────────────────────────
      addRecentProject: (project) => set((state) => ({
        recentProjects: [
          project,
          ...state.recentProjects.filter((p) => p.id !== project.id),
        ].slice(0, MAX_RECENT_PROJECTS),
      })),

      clearProject: () => set({
        currentProject: null,
        selectedFile: null,
        chatMessages: [],
        generationTimeMs: 0,
      }),

      updateFileContent: (path, content) =>
        set((state) => {
          if (!state.currentProject) return {};
          return {
            currentProject: {
              ...state.currentProject,
              files: state.currentProject.files.map((f) =>
                f.path === path ? { ...f, content } : f
              ),
            },
          };
        }),

      // ── Notifications ────────────────────────────────────────────────────
      addNotification: (n) => set((state) => ({
        notifications: [...state.notifications, { ...n, id: crypto.randomUUID() }],
      })),
      removeNotification: (id) => set((state) => ({
        notifications: state.notifications.filter((n) => n.id !== id),
      })),

      // ── Settings ────────────────────────────────────────────────────────
      setAiProvider: (provider) => set({ aiProvider: provider }),
      setTheme:      (theme)    => set({ theme }),
    }),
    {
      name: STORAGE_KEYS.SETTINGS,
      partialize: (state) => ({
        recentProjects:      state.recentProjects,
        aiProvider:          state.aiProvider,
        theme:               state.theme,
        selectedProjectType: state.selectedProjectType,
        sidebarOpen:         state.sidebarOpen,
      }),
    },
  ),
);
