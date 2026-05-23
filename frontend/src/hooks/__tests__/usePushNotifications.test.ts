import { renderHook, waitFor } from "@testing-library/react";
import { usePushNotifications } from "../usePushNotifications";

jest.mock("@/lib/api", () => ({
  api: {
    get: jest.fn().mockResolvedValue({ data: { public_key: "BPcS-Y5-Ct2-J8e-H3q-R7k-A9d-F2g-E1c-V4b-W9j-X6n-Y8z" } }),
  },
}));

describe("usePushNotifications", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("should initialize and provide subscribeToPush function", () => {
    const { result } = renderHook(() => usePushNotifications());

    expect(result.current.subscribeToPush).toBeDefined();
    expect(typeof result.current.subscribeToPush).toBe("function");
  });

  it("should provide getSubscriptionStatus function", () => {
    const { result } = renderHook(() => usePushNotifications());

    expect(result.current.getSubscriptionStatus).toBeDefined();
    expect(typeof result.current.getSubscriptionStatus).toBe("function");
  });

  it("should indicate push notifications not supported when service worker missing", async () => {
    const originalServiceWorker = navigator.serviceWorker;
    delete (navigator as any).serviceWorker;

    const { result } = renderHook(() => usePushNotifications());

    const status = await result.current.getSubscriptionStatus();

    expect(status.supported).toBe(false);

    (navigator as any).serviceWorker = originalServiceWorker;
  });

  it("should return null subscription when service worker not available", async () => {
    const originalServiceWorker = navigator.serviceWorker;
    delete (navigator as any).serviceWorker;

    const { result } = renderHook(() => usePushNotifications());

    const subscription = await result.current.subscribeToPush();

    expect(subscription).toBeNull();

    (navigator as any).serviceWorker = originalServiceWorker;
  });
});