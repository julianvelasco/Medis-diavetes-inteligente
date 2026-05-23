"use client";

import { useEffect } from "react";
import { useGlucoseWebSocket } from "@/hooks/useGlucoseWebSocket";
import { useGlucoseStore, useAuthStore, useNotificationStore } from "@/store";
import { useQueryClient } from "@tanstack/react-query";

export function RealTimeManager() {
  const { isAuthenticated, token } = useAuthStore();
  const { addReading: addGlucoseReading, setLive } = useGlucoseStore();
  const { addNotification } = useNotificationStore();
  const queryClient = useQueryClient();

  const { connect, disconnect, isConnected } = useGlucoseWebSocket({
    onGlucoseReading: (data) => {
      console.log("Real-time glucose reading received:", data);
      
      // 1. Actualizar el store de glucosa (esto actualizará gráficas e indicadores al instante)
      addGlucoseReading({
        datetime: data.timestamp,
        value: data.value,
        alert: data.alert,
        meal_context: (data as { meal_context?: string }).meal_context || null
      });

      // 2. Si hay una notificación adjunta, añadirla al sistema de notificaciones
      if (data.notification) {
        addNotification({
          title: data.notification.title,
          message: data.notification.body,
          type: data.alert === "critical" ? "critical" : "warning",
          read: false,
        });

        // Opcional: Usar la API de Notificaciones del navegador si está permitida
        if ("Notification" in window && Notification.permission === "granted") {
          new Notification(data.notification.title, {
            body: data.notification.body,
            icon: "/favicon.ico",
            tag: data.notification.tag,
          });
        }
      }

      // 3. Invalidar queries de React Query para asegurar consistencia a largo plazo
      queryClient.invalidateQueries({ queryKey: ["glucose-trends"] });
    },
    onConnected: () => {
      console.log("Real-time communication active");
      setLive(true);
    },
    onDisconnected: () => {
      setLive(false);
    },
    onError: (error) => {
      console.error("Real-time error:", error);
      setLive(false);
    }
  });


  useEffect(() => {
    if (isAuthenticated && token) {
      connect();
    } else {
      disconnect();
    }
    
    return () => {
      disconnect();
    };
  }, [isAuthenticated, token, connect, disconnect]);

  // Este componente no renderiza nada, solo gestiona la lógica de fondo
  return null;
}
