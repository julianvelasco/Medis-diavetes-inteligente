"use client";

import { useState, useEffect } from "react";
import { ProtectedRoute } from "@/components/ui/ProtectedRoute";
import { MainLayout } from "@/components/ui/MainLayout";
import { Bell, BellOff, Check, AlertCircle, Shield, Clock, Send, Sparkles, MessageSquare } from "lucide-react";
import { usePushNotifications } from "@/hooks/usePushNotifications";
import { notificationsAPI } from "@/lib/api";
import { useMutation, useQuery } from "@tanstack/react-query";
import { clsx } from "clsx";

const NOTIFICATION_TYPES = [
  {
    id: "critical_glucose",
    label: "Alertas críticas",
    description: "Glucosa extremadamente baja o alta (<54 o >250 mg/dL)",
    icon: AlertCircle,
    color: "text-rose-600 bg-rose-50",
  },
  {
    id: "glucose_out_of_range",
    label: "Fuera de rango",
    description: "Cuando sales de tu rango objetivo (70-180 mg/dL)",
    icon: Bell,
    color: "text-amber-600 bg-amber-50",
  },
  {
    id: "ai_insights",
    label: "Insights de IA",
    description: "Recomendaciones personalizadas de Claude",
    icon: Sparkles,
    color: "text-indigo-600 bg-indigo-50",
  },
  {
    id: "medication_reminder",
    label: "Medicamentos",
    description: "Recordatorios para tus tomas e inyecciones",
    icon: Clock,
    color: "text-teal-600 bg-teal-50",
  },
  {
    id: "weekly_report",
    label: "Informes Semanales",
    description: "Resumen detallado de tu progreso metabólico",
    icon: Send,
    color: "text-slate-600 bg-slate-50",
  },
];

export default function NotificationsPage() {
  const { subscribeToPush, unsubscribeFromPush, getSubscriptionStatus } = usePushNotifications();
  const [pushEnabled, setPushEnabled] = useState(false);
  const [loadingPush, setLoadingPush] = useState(true);

  const { data: status } = useQuery({
    queryKey: ["push-status"],
    queryFn: getSubscriptionStatus,
    refetchOnMount: true,
  });

  useEffect(() => {
    if (status) {
      setPushEnabled(status.subscribed);
      setLoadingPush(false);
    }
  }, [status]);

  const updatePrefs = useMutation({
    mutationFn: (prefs: Record<string, boolean>) => notificationsAPI.updatePreferences(prefs),
  });

  const handleTogglePush = async () => {
    setLoadingPush(true);
    try {
      if (pushEnabled) {
        await unsubscribeFromPush();
        await notificationsAPI.unregisterPush();
        setPushEnabled(false);
      } else {
        const subscription = await subscribeToPush();
        if (subscription) {
          await notificationsAPI.registerPush(subscription);
          setPushEnabled(true);
        }
      }
    } catch (error) {
      console.error("Error toggling push:", error);
    } finally {
      setLoadingPush(false);
    }
  };

  const handleTogglePref = (id: string, enabled: boolean) => {
    updatePrefs.mutate({ [id]: enabled });
  };

  return (
    <ProtectedRoute>
      <MainLayout>
        <div className="max-w-3xl mx-auto space-y-10">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div>
              <h1 className="text-3xl font-bold text-slate-900 tracking-tight flex items-center gap-3">
                <div className="p-2 bg-teal-600 text-white rounded-xl shadow-lg shadow-teal-100">
                  <Bell size={24} />
                </div>
                Notificaciones
              </h1>
              <p className="text-slate-500 mt-2 font-medium">
                Personaliza cómo y cuándo quieres recibir alertas sobre tu salud.
              </p>
            </div>
          </div>

          {/* Master Toggle Section */}
          <div className={clsx(
            "glass-card p-8 flex items-center justify-between transition-all duration-500",
            pushEnabled ? "bg-teal-50/30 border-teal-100" : "bg-white"
          )}>
            <div className="flex items-center gap-5">
              <div className={clsx(
                "w-14 h-14 rounded-2xl flex items-center justify-center transition-colors duration-300",
                pushEnabled ? "bg-teal-600 text-white shadow-lg shadow-teal-100" : "bg-slate-100 text-slate-400"
              )}>
                {pushEnabled ? <Bell size={28} /> : <BellOff size={28} />}
              </div>
              <div>
                <h3 className="text-lg font-bold text-slate-900">Notificaciones en tiempo real</h3>
                <p className="text-sm text-slate-500 mt-1 max-w-sm">
                  {status?.supported
                    ? pushEnabled
                      ? "Tu dispositivo está conectado para recibir alertas instantáneas."
                      : "Activa las notificaciones push para no perderte ninguna actualización crítica."
                    : "Tu navegador no soporta notificaciones push. Te recomendamos usar Chrome o Safari."}
                </p>
              </div>
            </div>
            
            <button
              onClick={handleTogglePush}
              disabled={loadingPush || !status?.supported}
              className={clsx(
                "relative inline-flex h-8 w-14 items-center rounded-full transition-all duration-300 focus:outline-none",
                pushEnabled ? "bg-teal-600" : "bg-slate-200",
                loadingPush && "opacity-50 cursor-not-allowed"
              )}
            >
              <span
                className={clsx(
                  "inline-block h-6 w-6 transform rounded-full bg-white transition-all duration-300 shadow-sm",
                  pushEnabled ? "translate-x-7" : "translate-x-1"
                )}
              />
            </button>
          </div>

          {!status?.supported && (
            <div className="p-4 bg-amber-50 border border-amber-100 rounded-2xl flex items-center gap-3">
              <AlertCircle className="text-amber-600 shrink-0" size={20} />
              <p className="text-xs font-semibold text-amber-700">
                La tecnología de notificaciones push requiere un navegador moderno y una conexión HTTPS.
              </p>
            </div>
          )}

          {/* Detailed Preferences */}
          <div className="space-y-6">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-widest px-1">Preferencias por tipo</h2>
            
            <div className="grid grid-cols-1 gap-4">
              {NOTIFICATION_TYPES.map((type) => (
                <div
                  key={type.id}
                  className="glass-card flex items-center justify-between p-5 hover:bg-slate-50/50 transition-all group"
                >
                  <div className="flex items-center gap-4">
                    <div className={clsx("p-3 rounded-xl transition-colors group-hover:scale-110 duration-300", type.color)}>
                      <type.icon size={20} />
                    </div>
                    <div>
                      <p className="text-sm font-bold text-slate-900">{type.label}</p>
                      <p className="text-xs text-slate-500 font-medium">{type.description}</p>
                    </div>
                  </div>
                  
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input 
                      type="checkbox" 
                      className="sr-only peer" 
                      defaultChecked={true}
                      onChange={(e) => handleTogglePref(type.id, e.target.checked)}
                    />
                    <div className="w-11 h-6 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-teal-600"></div>
                  </label>
                </div>
              ))}
            </div>
          </div>

          {/* Advanced Scheduling */}
          <div className="glass-card p-8">
            <div className="flex items-center gap-3 mb-8">
              <div className="p-2 bg-indigo-50 text-indigo-600 rounded-lg">
                <Clock size={18} />
              </div>
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Programación de Recordatorios</h2>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div className="space-y-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-widest block px-1">Hora inicio día</label>
                <div className="relative">
                  <input 
                    type="time" 
                    className="w-full p-4 bg-slate-50 border-2 border-transparent focus:border-teal-500 focus:bg-white rounded-2xl transition-all outline-none text-sm font-bold text-slate-700" 
                    defaultValue="08:00" 
                  />
                </div>
              </div>
              <div className="space-y-2">
                <label className="text-[11px] font-bold text-slate-400 uppercase tracking-widest block px-1">Frecuencia de avisos</label>
                <div className="relative">
                  <select className="w-full p-4 bg-slate-50 border-2 border-transparent focus:border-teal-500 focus:bg-white rounded-2xl transition-all outline-none text-sm font-bold text-slate-700 appearance-none">
                    <option value="60">Cada 1 hora</option>
                    <option value="120">Cada 2 horas</option>
                    <option value="180" selected>Cada 3 horas</option>
                    <option value="240">Cada 4 horas</option>
                  </select>
                  <div className="absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-slate-400">
                    <Check size={16} />
                  </div>
                </div>
              </div>
            </div>
            
            <div className="mt-8 flex items-start gap-3 p-4 bg-indigo-50/50 rounded-2xl border border-indigo-50">
              <Shield className="text-indigo-400 shrink-0" size={16} />
              <p className="text-[10px] font-bold text-indigo-500 uppercase tracking-widest leading-relaxed">
                Los recordatorios automáticos se envían de forma inteligente para no interrumpir tu sueño y basándose en tus patrones históricos.
              </p>
            </div>
          </div>
        </div>
      </MainLayout>
    </ProtectedRoute>
  );
}