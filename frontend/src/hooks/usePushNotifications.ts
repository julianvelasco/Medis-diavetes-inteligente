"use client";

import { useEffect, useCallback, useState } from "react";
import { api } from "@/lib/api";

declare global {
  interface Window {
    registration: ServiceWorkerRegistration | undefined;
  }
}

export function usePushNotifications() {
  const [vapidKey, setVapidKey] = useState<string>("");

  useEffect(() => {
    api.get<{ public_key: string }>("/notifications/push/vapid-key")
      .then((res) => {
        if (res.data?.public_key) {
          setVapidKey(res.data.public_key);
        }
      })
      .catch(() => {
        const envKey = process.env.NEXT_PUBLIC_VAPID_PUBLIC_KEY;
        if (envKey) setVapidKey(envKey);
      });
  }, []);

  const subscribeToPush = useCallback(async () => {
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) {
      console.warn("Push notifications no soportadas en este navegador.");
      return null;
    }

    if (!vapidKey) {
      console.warn("VAPID key no disponible.");
      return null;
    }

    try {
      const registration = await navigator.serviceWorker.register("/sw.js");
      window.registration = registration;

      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(vapidKey) as BufferSource,
      });

      const data = subscription.toJSON();
      return {
        endpoint: data.endpoint!,
        keys: {
          p256dh: data.keys!.p256dh!,
          auth: data.keys!.auth!,
        },
      };
    } catch (error) {
      console.error("Error al suscribirse a push:", error);
      return null;
    }
  }, [vapidKey]);

  const unsubscribeFromPush = useCallback(async () => {
    if (!window.registration) return;

    try {
      const subscription = await window.registration.pushManager.getSubscription();
      if (subscription) {
        await subscription.unsubscribe();
      }
    } catch (error) {
      console.error("Error al cancelar suscripcion:", error);
    }
  }, []);

  const getSubscriptionStatus = useCallback(async () => {
    if (!("serviceWorker" in navigator)) return { supported: false, subscribed: false };

    try {
      const registration = await navigator.serviceWorker.register("/sw.js");
      window.registration = registration;
      const subscription = await registration.pushManager.getSubscription();
      return { supported: true, subscribed: !!subscription };
    } catch {
      return { supported: true, subscribed: false };
    }
  }, []);

  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(console.error);
    }
  }, []);

  return {
    subscribeToPush,
    unsubscribeFromPush,
    getSubscriptionStatus,
  };
}

function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}