"use client";
import { ProtectedRoute } from "@/components/ui/ProtectedRoute";
import { MainLayout } from "@/components/ui/MainLayout";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { consentAPI } from "@/lib/consentApi";
import { Shield, Check, X, Eye, Lock, FileText, ExternalLink, ShieldAlert, History } from "lucide-react";
import { useState } from "react";
import { clsx } from "clsx";

export default function ConsentPage() {
  const queryClient = useQueryClient();
  const [revoking, setRevoking] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["consents"],
    queryFn: () => consentAPI.getMyConsents(),
  });

  const revokeMutation = useMutation({
    mutationFn: (type: string) => consentAPI.revoke(type),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["consents"] });
      setRevoking(null);
    },
  });

  const consents = data?.consents || [];
  const hasHabeas = data?.has_habeas_data || false;

  const handleRevoke = async (consent_type: string) => {
    if (!confirm("¿Estás seguro de que deseas revocar este consentimiento? Perderás acceso a funciones personalizadas.")) {
      return;
    }
    setRevoking(consent_type);
    await revokeMutation.mutateAsync(consent_type);
  };

  return (
    <ProtectedRoute>
      <MainLayout>
        <div className="max-w-3xl mx-auto space-y-10">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div>
              <h1 className="text-3xl font-bold text-slate-900 tracking-tight flex items-center gap-3">
                <div className="p-2 bg-teal-600 text-white rounded-xl shadow-lg shadow-teal-100">
                  <Shield size={24} />
                </div>
                Privacidad y Datos
              </h1>
              <p className="text-slate-500 mt-2 font-medium">
                Gestiona tus autorizaciones de tratamiento de datos personales (Ley 1581 - Colombia).
              </p>
            </div>
          </div>

          {/* Status Main Card */}
          <div className={clsx(
            "glass-card overflow-hidden border-l-4 transition-all duration-500",
            hasHabeas ? "border-l-teal-500" : "border-l-rose-500"
          )}>
            <div className="p-8">
              <div className="flex items-center justify-between mb-8">
                <div className="flex items-center gap-3">
                  <div className={clsx(
                    "p-2 rounded-lg",
                    hasHabeas ? "bg-teal-50 text-teal-600" : "bg-rose-50 text-rose-600"
                  )}>
                    {hasHabeas ? <Lock size={20} /> : <ShieldAlert size={20} />}
                  </div>
                  <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Habeas Data (Autorización General)</h2>
                </div>
                <div className={clsx(
                  "px-3 py-1 rounded-full text-[10px] font-bold uppercase tracking-widest",
                  hasHabeas ? "bg-teal-100 text-teal-700" : "bg-rose-100 text-rose-700"
                )}>
                  {hasHabeas ? "Activo" : "Sin Autorización"}
                </div>
              </div>

              <div className="space-y-4">
                <p className="text-slate-600 text-sm leading-relaxed">
                  Autorización para el tratamiento de datos sensibles de salud conforme a la normativa vigente. 
                  Esta autorización es necesaria para que la IA de Medi pueda analizar tus tendencias y ofrecerte insights personalizados.
                </p>
                
                <div className="flex flex-wrap gap-4 pt-4">
                  {!hasHabeas ? (
                    <button
                      onClick={() => consentAPI.grant({ consent_type: "habeas_data", version: "1.0", granted: true }).then(() => queryClient.invalidateQueries({ queryKey: ["consents"] }))}
                      className="btn-primary flex items-center gap-2 px-6"
                    >
                      <Check size={18} />
                      Aceptar Autorización
                    </button>
                  ) : (
                    <button
                      onClick={() => handleRevoke("habeas_data")}
                      className="px-6 py-2 bg-white border-2 border-rose-100 text-rose-600 rounded-xl text-sm font-bold hover:bg-rose-50 hover:border-rose-200 transition-all disabled:opacity-50"
                      disabled={revoking === "habeas_data"}
                    >
                      {revoking === "habeas_data" ? "Procesando..." : "Revocar mi consentimiento"}
                    </button>
                  )}
                  <button className="flex items-center gap-2 px-4 py-2 text-slate-500 hover:text-slate-700 text-sm font-semibold transition-colors">
                    <FileText size={16} />
                    Leer términos legales
                  </button>
                </div>
              </div>
            </div>
            
            {!hasHabeas && (
              <div className="bg-rose-50 p-4 border-t border-rose-100">
                <p className="text-[11px] font-bold text-rose-700 uppercase tracking-wider text-center">
                  ⚠️ Algunas funcionalidades de IA y reportes están desactivadas por falta de consentimiento.
                </p>
              </div>
            )}
          </div>

          {/* History Section */}
          <div className="space-y-6">
            <div className="flex items-center justify-between px-1">
              <h2 className="text-xs font-bold text-slate-400 uppercase tracking-widest flex items-center gap-2">
                <History size={14} />
                Historial de Registro
              </h2>
            </div>
            
            <div className="glass-card divide-y divide-slate-50">
              {isLoading ? (
                <div className="p-10 text-center animate-pulse text-slate-400 font-bold uppercase tracking-widest text-[10px]">
                  Consultando registros seguros...
                </div>
              ) : consents.length === 0 ? (
                <div className="p-10 text-center text-slate-500 text-sm italic">
                  No hay eventos registrados en tu historial de privacidad.
                </div>
              ) : (
                consents.map((consent: { id: string; consent_type: string; status: string; version: string; granted_at: string | null; revoked_at: string | null }) => (
                  <div key={consent.id} className="p-6 flex items-center justify-between group hover:bg-slate-50/30 transition-all">
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 rounded-xl bg-slate-100 flex items-center justify-center text-slate-400 group-hover:bg-white group-hover:shadow-sm transition-all">
                        <Shield size={18} />
                      </div>
                      <div>
                        <p className="text-sm font-bold text-slate-900">{consent.consent_type.replace("_", " ").toUpperCase()}</p>
                        <p className="text-[10px] font-semibold text-slate-500 mt-0.5">
                          Versión {consent.version} • {consent.granted_at ? new Date(consent.granted_at).toLocaleDateString("es-ES") : "N/A"}
                        </p>
                      </div>
                    </div>
                    <div className={clsx(
                      "px-3 py-1 rounded-lg text-[10px] font-bold uppercase tracking-widest",
                      consent.status === "granted" ? "bg-teal-50 text-teal-600" : "bg-slate-100 text-slate-400"
                    )}>
                      {consent.status === "granted" ? "Otorgado" : "Revocado"}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Activity Logs Link */}
          <div className="glass-card p-8 bg-gradient-to-br from-indigo-600 to-indigo-800 text-white relative overflow-hidden group">
            <div className="relative z-10">
              <h3 className="text-lg font-bold flex items-center gap-2">
                <Eye size={20} />
                Registro de Auditoría
              </h3>
              <p className="text-indigo-100/80 text-sm mt-2 max-w-md leading-relaxed">
                Medi mantiene un registro inmutable de todos los accesos a tu información para garantizar transparencia total.
              </p>
              <button className="mt-6 flex items-center gap-2 text-sm font-bold bg-white/10 hover:bg-white/20 px-6 py-3 rounded-xl transition-all">
                Explorar Activity Logs
                <ExternalLink size={14} />
              </button>
            </div>
            {/* Abstract Background Element */}
            <div className="absolute -right-10 -bottom-10 w-40 h-40 bg-white/5 rounded-full blur-3xl group-hover:bg-white/10 transition-all duration-700" />
          </div>
        </div>
      </MainLayout>
    </ProtectedRoute>
  );
}