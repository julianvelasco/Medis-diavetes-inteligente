import { create } from "zustand";
import { persist } from "zustand/middleware";
import { User, Token } from "@/types";

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  setAuth: (user: User, token: string) => void;
  clearAuth: () => void;
  setLoading: (loading: boolean) => void;
  updateUser: (user: Partial<User>) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: false,

      setAuth: (user, token) =>
        set({ user, token, isAuthenticated: true, isLoading: false }),

      clearAuth: () =>
        set({ user: null, token: null, isAuthenticated: false, isLoading: false }),

      setLoading: (loading) => set({ isLoading: loading }),

      updateUser: (updates) =>
        set((state) => ({
          user: state.user ? { ...state.user, ...updates } : null,
        })),
    }),
    {
      name: "empoderamiento-auth",
      partialize: (state) => ({ user: state.user, token: state.token }),
    }
  )
);

interface NotificationState {
  notifications: Array<{ id: string; title: string; message: string; read: boolean; created_at: string; type: string }>;
  unreadCount: number;
  addNotification: (notification: Omit<NotificationState["notifications"][0], "id" | "created_at">) => void;
  markAsRead: (id: string) => void;
  markAllAsRead: () => void;
  clearNotifications: () => void;
}

export const useNotificationStore = create<NotificationState>((set) => ({
  notifications: [],
  unreadCount: 0,

  addNotification: (notification) =>
    set((state) => {
      const newNotification = {
        ...notification,
        id: crypto.randomUUID(),
        created_at: new Date().toISOString(),
        read: false,
      };
      return {
        notifications: [newNotification, ...state.notifications],
        unreadCount: state.unreadCount + 1,
      };
    }),

  markAsRead: (id) =>
    set((state) => {
      const notification = state.notifications.find((n) => n.id === id);
      if (!notification || notification.read) return state;
      return {
        notifications: state.notifications.map((n) =>
          n.id === id ? { ...n, read: true } : n
        ),
        unreadCount: Math.max(0, state.unreadCount - 1),
      };
    }),

  markAllAsRead: () =>
    set((state) => ({
      notifications: state.notifications.map((n) => ({ ...n, read: true })),
      unreadCount: 0,
    })),

  clearNotifications: () => set({ notifications: [], unreadCount: 0 }),
}));

interface GlucoseState {
  latestGlucose: number | null;
  latestAlert: "normal" | "warning" | "critical" | null;
  history: Array<{ datetime: string; value: number; alert: string; meal_context: string | null }>;
  targetMin: number;
  targetMax: number;
  isLive: boolean;
  setLatestGlucose: (value: number, alert: string) => void;
  setHistory: (history: Array<{ datetime: string; value: number; alert: string; meal_context: string | null }>) => void;
  addReading: (reading: { datetime: string; value: number; alert: string; meal_context: string | null }) => void;
  setTargets: (min: number, max: number) => void;
  setLive: (isLive: boolean) => void;
}

export const useGlucoseStore = create<GlucoseState>((set) => ({
  latestGlucose: null,
  latestAlert: null,
  history: [],
  targetMin: 70,
  targetMax: 180,
  isLive: false,


  setLatestGlucose: (value, alert) => set({ latestGlucose: value, latestAlert: alert as "normal" | "warning" | "critical" | null }),

  setHistory: (history) => set({ history }),

  addReading: (reading) => set((state) => ({
    latestGlucose: reading.value,
    latestAlert: reading.alert as "normal" | "warning" | "critical" | null,
    history: [reading, ...state.history].slice(0, 100)
  })),

  setTargets: (min, max) => set({ targetMin: min, targetMax: max }),

  setLive: (isLive) => set({ isLive }),
}));