"use client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { RealTimeManager } from "@/components/RealTimeManager";
import { PWAInstallPrompt } from "@/components/ui/PWAInstallPrompt";

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000,
            retry: 1,
          },
        },
      })
  );
  return (
    <QueryClientProvider client={queryClient}>
      <RealTimeManager />
      <PWAInstallPrompt />
      {children}
    </QueryClientProvider>
  );
}