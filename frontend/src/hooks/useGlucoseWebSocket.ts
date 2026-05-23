"use client";

import { useEffect, useRef, useCallback, useState } from "react";
import { getToken } from "@/lib/auth";

// Corregimos la URL base para que coincida con el prefijo /api/v1/ws definido en el backend
const getWsUrl = () => {
  if (process.env.NEXT_PUBLIC_WS_URL) return process.env.NEXT_PUBLIC_WS_URL;
  if (typeof window !== "undefined") {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    return `${protocol}//${window.location.host}/api/v1`;
  }
  return "ws://localhost:8000/api/v1";
};

const WS_BASE_URL = getWsUrl();

interface UseGlucoseWebSocketOptions {
  onGlucoseReading?: (data: {
    value: number;
    timestamp: string;
    alert: string;
    notification?: {
      title: string;
      body: string;
      tag: string;
      requireInteraction?: boolean;
      data: Record<string, unknown>;
    };
  }) => void;
  onPrediction?: (data: { predicted_value: number; horizon_minutes: number; confidence: number }) => void;
  onConnected?: () => void;
  onDisconnected?: () => void;
  onError?: (error: string) => void;
}

export function useGlucoseWebSocket(options: UseGlucoseWebSocketOptions = {}) {
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pingIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const maxReconnectAttempts = 10;

  // Use a ref to the connect function to avoid temporal dead zone issues in closures
  const connectRef = useRef<() => void>(() => {});

  const connect = useCallback(() => {
    // Evitar múltiples conexiones si ya está abierto o conectando
    if (wsRef.current?.readyState === WebSocket.OPEN || wsRef.current?.readyState === WebSocket.CONNECTING) {
      return;
    }

    const token = getToken();
    if (!token) {
      options.onError?.("No hay token de autenticación");
      return;
    }

    try {
      const ws = new WebSocket(`${WS_BASE_URL}/ws/glucose/${token}`);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log("WebSocket connected to Medi Stream");
        setIsConnected(true);
        reconnectAttemptsRef.current = 0;
        options.onConnected?.();

        pingIntervalRef.current = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: "ping" }));
          }
        }, 30000);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          switch (data.type) {
            case "glucose_reading":
              if (data.alert?.includes("warning")) {
                data.alert = "warning";
              }
              options.onGlucoseReading?.(data);
              break;
            case "prediction":
              options.onPrediction?.(data);
              break;
            case "error":
              options.onError?.(data.message);
              break;
            case "connected":
              console.log("Medi stream: handshake success");
              break;
            case "disconnected":
              options.onDisconnected?.();
              break;
            case "pong":
              break;
          }
        } catch (e) {
          console.error("Error parsing WebSocket message", e);
        }
      };

      ws.onerror = (e) => {
        console.error("WebSocket Error:", e);
        options.onError?.("Error de conexión con el servidor de tiempo real");
      };

      ws.onclose = (event) => {
        console.warn(`WebSocket closed: ${event.code} ${event.reason}`);
        setIsConnected(false);
        if (pingIntervalRef.current) clearInterval(pingIntervalRef.current);

        if (event.code === 1000 || event.code === 4001) return;

        if (reconnectAttemptsRef.current < maxReconnectAttempts) {
          const delay = Math.min(1000 * Math.pow(1.5, reconnectAttemptsRef.current), 30000);
          console.log(`Reconnecting in ${delay}ms...`);
          reconnectTimeoutRef.current = setTimeout(() => {
            reconnectAttemptsRef.current++;
            connectRef.current();
          }, delay);
        } else {
          options.onError?.("Se perdió la conexión en tiempo real. Recarga la página.");
        }
      };
    } catch (e) {
      console.error("Failed to create WebSocket:", e);
    }
  }, [options]);

  useEffect(() => {
    connectRef.current = connect;
  }, [connect]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
    if (pingIntervalRef.current) clearInterval(pingIntervalRef.current);
    if (wsRef.current) {
      wsRef.current.close(1000, "User disconnected");
      wsRef.current = null;
    }
  }, []);

  const sendGlucoseReading = useCallback((value: number, timestamp?: string) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: "glucose_reading",
        value,
        timestamp: timestamp || new Date().toISOString(),
      }));
    }
  }, []);

  const subscribePredictions = useCallback((horizon_minutes = 30) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: "subscribe_predictions",
        horizon_minutes,
      }));
    }
  }, []);

  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    connect,
    disconnect,
    sendGlucoseReading,
    subscribePredictions,
    isConnected,
    };
    }