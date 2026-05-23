"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Download, X, Smartphone } from "lucide-react";

declare global {
  interface Window {
    deferredPrompt: BeforeInstallPromptEvent | null;
  }
}

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export function PWAInstallPrompt() {
  const router = useRouter();
  const [showPrompt, setShowPrompt] = useState(false);
  const [dismissed, setDismissed] = useState(false);
  const [isInstalled, setIsInstalled] = useState(false);

  useEffect(() => {
    const checkInstallation = () => {
      if (window.matchMedia("(display-mode: standalone)").matches) {
        setIsInstalled(true);
        return;
      }

      if ((navigator as Navigator & { standalone?: boolean }).standalone === true) {
        setIsInstalled(true);
        return;
      }

      const dismissedStored = localStorage.getItem("pwa-install-dismissed");
      if (dismissedStored) {
        const dismissedTime = parseInt(dismissedStored);
        const now = Date.now();
        if (now - dismissedTime < 7 * 24 * 60 * 60 * 1000) {
          setDismissed(true);
        } else {
          localStorage.removeItem("pwa-install-dismissed");
        }
      }
    };

    checkInstallation();

    const handleBeforeInstallPrompt = (e: Event) => {
      e.preventDefault();
      if (!dismissed && !isInstalled) {
        window.deferredPrompt = e as BeforeInstallPromptEvent;
        setTimeout(() => setShowPrompt(true), 3000);
      }
    };

    window.addEventListener("beforeinstallprompt", handleBeforeInstallPrompt);

    return () => {
      window.removeEventListener("beforeinstallprompt", handleBeforeInstallPrompt);
    };
  }, [dismissed, isInstalled]);

  const handleInstall = async () => {
    if (!window.deferredPrompt) return;

    window.deferredPrompt.prompt();
    const { outcome } = await window.deferredPrompt.userChoice;

    window.deferredPrompt = null;

    if (outcome === "accepted") {
      setShowPrompt(false);
      setIsInstalled(true);
    }
  };

  const handleDismiss = () => {
    setShowPrompt(false);
    setDismissed(true);
    localStorage.setItem("pwa-install-dismissed", Date.now().toString());
  };

  if (isInstalled || !showPrompt) return null;

  return (
    <div
      style={{
        position: "fixed",
        bottom: "20px",
        left: "20px",
        right: "20px",
        maxWidth: "400px",
        margin: "0 auto",
        zIndex: 9999,
      }}
    >
      <div
        style={{
          background: "linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)",
          borderRadius: "16px",
          padding: "20px",
          boxShadow: "0 10px 40px rgba(59, 130, 246, 0.4)",
          color: "white",
        }}
      >
        <div style={{ display: "flex", alignItems: "flex-start", gap: "12px" }}>
          <div
            style={{
              background: "rgba(255,255,255,0.2)",
              borderRadius: "12px",
              padding: "10px",
              display: "flex",
            }}
          >
            <Smartphone size={24} />
          </div>
          <div style={{ flex: 1 }}>
            <h3
              style={{
                fontSize: "16px",
                fontWeight: 700,
                marginBottom: "4px",
              }}
            >
              Instala Empoderamiento Saludable
            </h3>
            <p
              style={{
                fontSize: "13px",
                opacity: 0.9,
                marginBottom: "12px",
                lineHeight: 1.4,
              }}
            >
              Añade la app a tu pantalla de inicio para acceso rápido y notificaciones en tiempo real.
            </p>
            <div style={{ display: "flex", gap: "8px" }}>
              <button
                onClick={handleInstall}
                style={{
                  background: "white",
                  color: "#3b82f6",
                  border: "none",
                  borderRadius: "8px",
                  padding: "10px 16px",
                  fontSize: "14px",
                  fontWeight: 600,
                  cursor: "pointer",
                  display: "flex",
                  alignItems: "center",
                  gap: "6px",
                }}
              >
                <Download size={16} />
                Instalar
              </button>
              <button
                onClick={handleDismiss}
                style={{
                  background: "transparent",
                  color: "white",
                  border: "1px solid rgba(255,255,255,0.3)",
                  borderRadius: "8px",
                  padding: "10px 12px",
                  fontSize: "14px",
                  cursor: "pointer",
                  display: "flex",
                  alignItems: "center",
                }}
              >
                <X size={16} />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}