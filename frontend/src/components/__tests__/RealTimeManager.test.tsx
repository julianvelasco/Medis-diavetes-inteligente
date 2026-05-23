import { render, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RealTimeManager } from "../RealTimeManager";
import { useGlucoseStore, useAuthStore, useNotificationStore } from "@/store";
import { useGlucoseWebSocket } from "@/hooks/useGlucoseWebSocket";

jest.mock("@/hooks/useGlucoseWebSocket", () => ({
  useGlucoseWebSocket: jest.fn(),
}));

jest.mock("@/store", () => ({
  useGlucoseStore: jest.fn(),
  useAuthStore: jest.fn(),
  useNotificationStore: jest.fn(),
}));

const mockUseGlucoseWebSocket = useGlucoseWebSocket as jest.MockedFunction<typeof useGlucoseWebSocket>;
const mockUseGlucoseStore = useGlucoseStore as jest.MockedFunction<typeof useGlucoseStore>;
const mockUseAuthStore = useAuthStore as jest.MockedFunction<typeof useAuthStore>;
const mockUseNotificationStore = useNotificationStore as jest.MockedFunction<typeof useNotificationStore>;

describe("RealTimeManager", () => {
  beforeEach(() => {
    jest.clearAllMocks();

    mockUseAuthStore.mockReturnValue({
      isAuthenticated: true,
      token: "test-token",
      user: null,
      setAuth: jest.fn(),
      clearAuth: jest.fn(),
      setLoading: jest.fn(),
      updateUser: jest.fn(),
    });

    mockUseGlucoseStore.mockReturnValue({
      latestGlucose: null,
      latestAlert: null,
      history: [],
      targetMin: 70,
      targetMax: 180,
      setLatestGlucose: jest.fn(),
      setHistory: jest.fn(),
      setTargets: jest.fn(),
      addReading: jest.fn(),
      setLive: jest.fn(),
    } as any);

    mockUseNotificationStore.mockReturnValue({
      notifications: [],
      unreadCount: 0,
      addNotification: jest.fn(),
      markAsRead: jest.fn(),
      markAllAsRead: jest.fn(),
      clearNotifications: jest.fn(),
    } as any);

    mockUseGlucoseWebSocket.mockReturnValue({
      connect: jest.fn(),
      disconnect: jest.fn(),
      sendGlucoseReading: jest.fn(),
      subscribePredictions: jest.fn(),
      isConnected: false,
    } as any);
  });

  it("should connect to WebSocket when authenticated", async () => {
    const mockConnect = jest.fn();
    const mockDisconnect = jest.fn();

    mockUseGlucoseWebSocket.mockReturnValue({
      connect: mockConnect,
      disconnect: mockDisconnect,
      sendGlucoseReading: jest.fn(),
      subscribePredictions: jest.fn(),
      isConnected: false,
    } as any);

    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <RealTimeManager />
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(mockConnect).toHaveBeenCalled();
    });
  });

  it("should disconnect when not authenticated", async () => {
    const mockConnect = jest.fn();
    const mockDisconnect = jest.fn();

    mockUseAuthStore.mockReturnValue({
      isAuthenticated: false,
      token: null,
      user: null,
      setAuth: jest.fn(),
      clearAuth: jest.fn(),
      setLoading: jest.fn(),
      updateUser: jest.fn(),
    } as any);

    mockUseGlucoseWebSocket.mockReturnValue({
      connect: mockConnect,
      disconnect: mockDisconnect,
      sendGlucoseReading: jest.fn(),
      subscribePredictions: jest.fn(),
      isConnected: false,
    } as any);

    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <RealTimeManager />
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(mockDisconnect).toHaveBeenCalled();
    });
  });

  it("should handle glucose reading and add notification", async () => {
    const mockAddReading = jest.fn();
    const mockAddNotification = jest.fn();
    const mockSetLive = jest.fn();
    const mockInvalidateQueries = jest.fn();

    mockUseGlucoseStore.mockReturnValue({
      latestGlucose: null,
      latestAlert: null,
      history: [],
      targetMin: 70,
      targetMax: 180,
      setLatestGlucose: jest.fn(),
      setHistory: jest.fn(),
      setTargets: jest.fn(),
      addReading: mockAddReading,
      setLive: mockSetLive,
    } as any);

    mockUseNotificationStore.mockReturnValue({
      notifications: [],
      unreadCount: 0,
      addNotification: mockAddNotification,
      markAsRead: jest.fn(),
      markAllAsRead: jest.fn(),
      clearNotifications: jest.fn(),
    } as any);

    let callback: ((data: any) => void) | null = null;

    mockUseGlucoseWebSocket.mockImplementation((config: any) => {
      callback = config.onGlucoseReading;
      return {
        connect: jest.fn(),
        disconnect: jest.fn(),
        sendGlucoseReading: jest.fn(),
        subscribePredictions: jest.fn(),
        isConnected: false,
      };
    });

    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <RealTimeManager />
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(callback).not.toBeNull();
    });

    if (callback) {
      (callback as Function)({
        value: 250,
        alert: "critical",
        timestamp: "2026-01-15T10:00:00Z",
        notification: {
          title: "ALERTA CRITICA",
          body: "Glucosa criticamente alta: 250 mg/dL",
          tag: "glucose-critical",
        },
      });

      expect(mockAddReading).toHaveBeenCalledWith({
        datetime: "2026-01-15T10:00:00Z",
        value: 250,
        alert: "critical",
        meal_context: null,
      });

      expect(mockAddNotification).toHaveBeenCalledWith({
        title: "ALERTA CRITICA",
        message: "Glucosa criticamente alta: 250 mg/dL",
        type: "critical",
        read: false,
      });
    }
  });

  it("should set live status on connection", async () => {
    const mockSetLive = jest.fn();

    mockUseGlucoseStore.mockReturnValue({
      latestGlucose: null,
      latestAlert: null,
      history: [],
      targetMin: 70,
      targetMax: 180,
      setLatestGlucose: jest.fn(),
      setHistory: jest.fn(),
      setTargets: jest.fn(),
      addReading: jest.fn(),
      setLive: mockSetLive,
    } as any);

    mockUseGlucoseWebSocket.mockImplementation((config: any) => {
      setTimeout(() => config.onConnected(), 0);
      return {
        connect: jest.fn(),
        disconnect: jest.fn(),
        sendGlucoseReading: jest.fn(),
        subscribePredictions: jest.fn(),
        isConnected: false,
      };
    });

    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <RealTimeManager />
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(mockSetLive).toHaveBeenCalledWith(true);
    });
  });
});