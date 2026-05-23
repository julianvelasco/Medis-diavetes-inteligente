import { useAuthStore, useGlucoseStore, useNotificationStore } from "..";

describe("useAuthStore", () => {
  beforeEach(() => {
    useAuthStore.setState({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: false,
    });
  });

  it("should have initial state", () => {
    const state = useAuthStore.getState();

    expect(state.user).toBeNull();
    expect(state.token).toBeNull();
    expect(state.isAuthenticated).toBe(false);
    expect(state.isLoading).toBe(false);
  });

  it("should set auth state", () => {
    const mockUser = { id: "1", email: "test@example.com", full_name: "Test User" };
    const mockToken = "test-token";

    useAuthStore.getState().setAuth(mockUser as any, mockToken);

    const state = useAuthStore.getState();

    expect(state.user).toEqual(mockUser);
    expect(state.token).toBe(mockToken);
    expect(state.isAuthenticated).toBe(true);
    expect(state.isLoading).toBe(false);
  });

  it("should clear auth state", () => {
    const mockUser = { id: "1", email: "test@example.com" } as any;
    useAuthStore.setState({ user: mockUser, token: "token", isAuthenticated: true });

    useAuthStore.getState().clearAuth();

    const state = useAuthStore.getState();

    expect(state.user).toBeNull();
    expect(state.token).toBeNull();
    expect(state.isAuthenticated).toBe(false);
  });

  it("should update user", () => {
    const mockUser = { id: "1", email: "test@example.com", full_name: "Test" };
    useAuthStore.setState({ user: mockUser as any });

    useAuthStore.getState().updateUser({ full_name: "Updated Name" });

    const state = useAuthStore.getState();
    expect(state.user?.full_name).toBe("Updated Name");
  });

  it("should set loading state", () => {
    useAuthStore.getState().setLoading(true);

    const state = useAuthStore.getState();
    expect(state.isLoading).toBe(true);
  });
});

describe("useGlucoseStore", () => {
  beforeEach(() => {
    useGlucoseStore.setState({
      latestGlucose: null,
      latestAlert: null,
      history: [],
      targetMin: 70,
      targetMax: 180,
    });
  });

  it("should have default targets", () => {
    const state = useGlucoseStore.getState();

    expect(state.targetMin).toBe(70);
    expect(state.targetMax).toBe(180);
  });

  it("should set latest glucose reading", () => {
    useGlucoseStore.getState().setLatestGlucose(120, "normal");

    const state = useGlucoseStore.getState();
    expect(state.latestGlucose).toBe(120);
    expect(state.latestAlert).toBe("normal");
  });

  it("should set history", () => {
    const mockHistory = [
      { datetime: "2026-01-15T10:00:00Z", value: 120, alert: "normal", meal_context: null },
      { datetime: "2026-01-15T09:00:00Z", value: 110, alert: "normal", meal_context: "pre-meal" },
    ];

    useGlucoseStore.getState().setHistory(mockHistory as any);

    const state = useGlucoseStore.getState();
    expect(state.history).toEqual(mockHistory);
  });

  it("should set targets", () => {
    useGlucoseStore.getState().setTargets(80, 140);

    const state = useGlucoseStore.getState();
    expect(state.targetMin).toBe(80);
    expect(state.targetMax).toBe(140);
  });
});

describe("useNotificationStore", () => {
  beforeEach(() => {
    useNotificationStore.setState({
      notifications: [],
      unreadCount: 0,
    });
  });

  it("should have initial state", () => {
    const state = useNotificationStore.getState();

    expect(state.notifications).toEqual([]);
    expect(state.unreadCount).toBe(0);
  });

  it("should add notification", () => {
    useNotificationStore.getState().addNotification({
      title: "Test Notification",
      message: "Test message",
      type: "warning",
      read: false,
    });

    const state = useNotificationStore.getState();

    expect(state.notifications.length).toBe(1);
    expect(state.notifications[0].title).toBe("Test Notification");
    expect(state.unreadCount).toBe(1);
  });

  it("should mark notification as read", () => {
    useNotificationStore.setState({
      notifications: [
        {
          id: "test-1",
          title: "Test",
          message: "Test",
          read: false,
          created_at: new Date().toISOString(),
          type: "warning",
        },
      ],
      unreadCount: 1,
    });

    useNotificationStore.getState().markAsRead("test-1");

    const state = useNotificationStore.getState();
    expect(state.notifications[0].read).toBe(true);
    expect(state.unreadCount).toBe(0);
  });

  it("should mark all as read", () => {
    useNotificationStore.setState({
      notifications: [
        { id: "1", title: "Test", message: "Test", read: false, created_at: "", type: "warning" },
        { id: "2", title: "Test2", message: "Test2", read: false, created_at: "", type: "critical" },
      ],
      unreadCount: 2,
    });

    useNotificationStore.getState().markAllAsRead();

    const state = useNotificationStore.getState();
    expect(state.notifications.every((n) => n.read)).toBe(true);
    expect(state.unreadCount).toBe(0);
  });

  it("should clear notifications", () => {
    useNotificationStore.setState({
      notifications: [
        { id: "1", title: "Test", message: "Test", read: false, created_at: "", type: "warning" },
      ],
      unreadCount: 1,
    });

    useNotificationStore.getState().clearNotifications();

    const state = useNotificationStore.getState();
    expect(state.notifications).toEqual([]);
    expect(state.unreadCount).toBe(0);
  });
});