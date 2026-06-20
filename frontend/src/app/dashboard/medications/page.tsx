"use client";
import { ProtectedRoute } from "@/components/ui/ProtectedRoute";
import { MainLayout } from "@/components/ui/MainLayout";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { medicationAPI, notificationsAPI } from "@/lib/api";
import { usePushNotifications } from "@/hooks/usePushNotifications";
import { Pill, Plus, Trash2, Edit2, Check, X, Clock, Calendar, ShieldCheck, AlertCircle, ChevronRight, Activity } from "lucide-react";
import { useState, useEffect, useCallback } from "react";
import { clsx } from "clsx";

export default function MedicationsPage() {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState({ name: "", dosage: "", frequency: "", is_insulin: false });
  const [error, setError] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["medications"],
    queryFn: () => medicationAPI.list(),
  });

  const createMutation = useMutation({
    mutationFn: () => medicationAPI.create(form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["medications"] });
      setShowForm(false);
      setForm({ name: "", dosage: "", frequency: "", is_insulin: false });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<{ name: string; dosage: string; frequency: string; is_active: boolean }> }) =>
      medicationAPI.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["medications"] });
      setEditingId(null);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => medicationAPI.delete(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["medications"] }),
  });

  const medications: Array<{ id: string; name: string; dosage: string | null; frequency: string | null; is_insulin: boolean; is_active: boolean }> = data?.data?.data || [];

  return (
    <ProtectedRoute>
      <MainLayout>
        <div className="max-w-4xl mx-auto space-y-10">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div>
              <h1 className="text-3xl font-bold text-slate-900 tracking-tight flex items-center gap-3">
                <div className="p-2 bg-teal-600 text-white rounded-xl shadow-lg shadow-teal-100">
                  <Pill size={24} />
                </div>
                Gestión de Medicación
              </h1>
              <p className="text-slate-500 mt-2 font-medium">
                Organiza tus tratamientos y mantén un control riguroso de tus dosis.
              </p>
            </div>
            <button 
              onClick={() => setShowForm(true)} 
              className="btn-primary flex items-center justify-center gap-2 px-6 py-3"
            >
              <Plus size={18} />
              Agregar Medicamento
            </button>
          </div>

          {isLoading ? (
            <div className="flex flex-col items-center justify-center py-20 animate-pulse">
              <div className="w-12 h-12 border-4 border-teal-100 border-t-teal-600 rounded-full animate-spin mb-4" />
              <p className="text-sm font-bold text-slate-400 uppercase tracking-widest">Cargando tratamiento...</p>
            </div>
          ) : medications.length === 0 ? (
            <div className="glass-card text-center py-20 flex flex-col items-center">
              <div className="w-20 h-20 bg-slate-50 rounded-full flex items-center justify-center text-slate-300 mb-6">
                <Pill size={40} />
              </div>
              <h3 className="text-xl font-bold text-slate-900">No hay medicamentos registrados</h3>
              <p className="text-slate-500 mt-2 max-w-xs mx-auto">
                Registra tus medicinas actuales para recibir recordatorios y ver cómo afectan tu glucosa.
              </p>
              <button 
                onClick={() => setShowForm(true)} 
                className="btn-primary mt-8 px-8"
              >
                Comenzar ahora
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {medications.map((med) => (
                <div 
                  key={med.id} 
                  className={clsx(
                    "glass-card flex items-start gap-4 p-6 group transition-all duration-300 hover:scale-[1.02] border-l-4",
                    med.is_active ? (med.is_insulin ? "border-l-indigo-500" : "border-l-teal-500") : "border-l-slate-200 opacity-60 grayscale-[0.5]"
                  )}
                >
                  <div className={clsx(
                    "w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 shadow-sm",
                    med.is_insulin ? "bg-indigo-50 text-indigo-600" : "bg-teal-50 text-teal-600"
                  )}>
                    <Pill size={24} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <h3 className="font-bold text-slate-900 truncate">{med.name}</h3>
                      {med.is_active ? (
                        <span className="flex-shrink-0 w-2 h-2 rounded-full bg-teal-500 shadow-lg shadow-teal-200" />
                      ) : (
                        <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Inactivo</span>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-x-3 gap-y-1">
                      <div className="flex items-center gap-1 text-slate-500">
                        <Activity size={12} className="text-slate-400" />
                        <span className="text-xs font-semibold">{med.dosage || "N/A"}</span>
                      </div>
                      <div className="flex items-center gap-1 text-slate-500">
                        <Clock size={12} className="text-slate-400" />
                        <span className="text-xs font-semibold">{med.frequency || "N/A"}</span>
                      </div>
                    </div>
                    {med.is_insulin && (
                      <div className="mt-3 inline-flex items-center gap-1.5 px-2 py-0.5 bg-indigo-50 text-indigo-700 rounded-md text-[10px] font-bold border border-indigo-100 uppercase tracking-wide">
                        <ShieldCheck size={10} />
                        Insulina
                      </div>
                    )}
                    
                    <div className="flex items-center gap-3 mt-5 pt-4 border-t border-slate-50 opacity-0 group-hover:opacity-100 transition-opacity">
                      <button
                        onClick={() => updateMutation.mutate({ id: med.id, data: { is_active: !med.is_active } })}
                        className="text-[10px] font-bold uppercase tracking-widest text-slate-400 hover:text-teal-600 transition-colors"
                      >
                        {med.is_active ? "Desactivar" : "Activar"}
                      </button>
                      <button
                        onClick={() => {
                          if (confirm("¿Estás seguro de eliminar este medicamento?")) {
                            deleteMutation.mutate(med.id);
                          }
                        }}
                        className="text-[10px] font-bold uppercase tracking-widest text-slate-400 hover:text-rose-600 transition-colors"
                      >
                        Eliminar
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          <MedicationRemindersCard />
        </div>

        {/* Modal Form */}
        {showForm && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fade-in">
            <div className="bg-white rounded-3xl w-full max-w-lg shadow-2xl overflow-hidden animate-fade-in">
              <div className="p-8 pb-4 flex items-center justify-between">
                <h3 className="text-xl font-bold text-slate-900">Nuevo Medicamento</h3>
                <button onClick={() => setShowForm(false)} className="p-2 hover:bg-slate-100 rounded-full text-slate-400 transition-colors">
                  <X size={20} />
                </button>
              </div>

              <div className="p-8 pt-4 space-y-6">
                {error && (
                  <div className="flex items-center gap-2 p-4 bg-rose-50 text-rose-700 rounded-2xl border border-rose-100 text-sm font-medium">
                    <AlertCircle size={18} />
                    {error}
                  </div>
                )}
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="md:col-span-2">
                    <label className="text-[11px] font-bold text-slate-400 uppercase tracking-widest block mb-2 px-1">Nombre</label>
                    <input 
                      className="w-full p-4 bg-slate-50 border-2 border-transparent focus:border-teal-500 focus:bg-white rounded-2xl transition-all outline-none text-sm font-semibold text-slate-700" 
                      value={form.name} 
                      onChange={(e) => {
                        setForm({ ...form, name: e.target.value });
                        setError("");
                      }} 
                      placeholder="Ej: Metformina, Insulina Glargina..." 
                    />
                  </div>
                  <div>
                    <label className="text-[11px] font-bold text-slate-400 uppercase tracking-widest block mb-2 px-1">Dosis</label>
                    <input 
                      className="w-full p-4 bg-slate-50 border-2 border-transparent focus:border-teal-500 focus:bg-white rounded-2xl transition-all outline-none text-sm font-semibold text-slate-700" 
                      value={form.dosage} 
                      onChange={(e) => setForm({ ...form, dosage: e.target.value })} 
                      placeholder="Ej: 500mg, 10 UI..." 
                    />
                  </div>
                  <div>
                    <label className="text-[11px] font-bold text-slate-400 uppercase tracking-widest block mb-2 px-1">Frecuencia</label>
                    <input 
                      className="w-full p-4 bg-slate-50 border-2 border-transparent focus:border-teal-500 focus:bg-white rounded-2xl transition-all outline-none text-sm font-semibold text-slate-700" 
                      value={form.frequency} 
                      onChange={(e) => setForm({ ...form, frequency: e.target.value })} 
                      placeholder="Ej: Cada 8h, en la cena..." 
                    />
                  </div>
                </div>

                <label className="flex items-center gap-3 p-4 bg-slate-50 rounded-2xl border border-slate-100 cursor-pointer hover:bg-slate-100 transition-colors group">
                  <div className={clsx(
                    "w-6 h-6 rounded-lg border-2 flex items-center justify-center transition-all",
                    form.is_insulin ? "bg-indigo-600 border-indigo-600 text-white" : "border-slate-300 group-hover:border-slate-400"
                  )}>
                    {form.is_insulin && <Check size={16} strokeWidth={3} />}
                  </div>
                  <input 
                    type="checkbox" 
                    className="hidden" 
                    checked={form.is_insulin} 
                    onChange={(e) => setForm({ ...form, is_insulin: e.target.checked })} 
                  />
                  <div>
                    <p className="text-sm font-bold text-slate-700">¿Es insulina?</p>
                    <p className="text-[10px] font-medium text-slate-400">Marca esta casilla para seguimiento de inyectables</p>
                  </div>
                </label>

                <div className="flex gap-3 pt-4">
                  <button 
                    onClick={() => {
                      if (!form.name) { setError("El nombre es requerido"); return; }
                      createMutation.mutate();
                    }}
                    className="btn-primary flex-1 py-4 text-base shadow-xl disabled:opacity-50"
                    disabled={createMutation.isPending}
                  >
                    {createMutation.isPending ? "Guardando..." : "Guardar Medicamento"}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </MainLayout>
    </ProtectedRoute>
  );
}

function MedicationRemindersCard() {
  const { subscribeToPush, unsubscribeFromPush, getSubscriptionStatus } = usePushNotifications();
  const [isSubscribed, setIsSubscribed] = useState(false);
  const [isPushSupported, setIsPushSupported] = useState(true);
  const [isUpdatingPush, setIsUpdatingPush] = useState(false);
  const [remindersEnabled, setRemindersEnabled] = useState(true);
  const [reminderTime, setReminderTime] = useState("08:00");
  const [reminderInterval, setReminderInterval] = useState(180);
  const [isSavingPrefs, setIsSavingPrefs] = useState(false);
  const [isTestingPush, setIsTestingPush] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; message: string } | null>(null);

  const checkSubscription = useCallback(async () => {
    const status = await getSubscriptionStatus();
    setIsPushSupported(status.supported);
    setIsSubscribed(status.subscribed);
  }, [getSubscriptionStatus]);

  useEffect(() => {
    checkSubscription();
  }, [checkSubscription]);

  const { data: prefsData, refetch: refetchPrefs } = useQuery({
    queryKey: ["notification-preferences"],
    queryFn: () => notificationsAPI.getPreferences(),
  });

  useEffect(() => {
    if (prefsData?.data) {
      setRemindersEnabled(prefsData.data.medication_reminder ?? true);
      setReminderTime(prefsData.data.reminder_time ?? "08:00");
      setReminderInterval(prefsData.data.reminder_interval_minutes ?? 180);
    }
  }, [prefsData]);

  const handleTogglePush = async () => {
    setIsUpdatingPush(true);
    setFeedback(null);
    try {
      if (isSubscribed) {
        await unsubscribeFromPush();
        await notificationsAPI.unregisterPush();
        setIsSubscribed(false);
        setFeedback({ type: "success", message: "Notificaciones desactivadas en este navegador." });
      } else {
        const sub = await subscribeToPush();
        if (sub) {
          await notificationsAPI.registerPush({
            endpoint: sub.endpoint,
            keys: { p256dh: sub.keys.p256dh, auth: sub.keys.auth }
          });
          setIsSubscribed(true);
          setFeedback({ type: "success", message: "¡Suscrito a notificaciones push con éxito!" });
        } else {
          setFeedback({ type: "error", message: "No se pudo activar las notificaciones. Por favor otorga los permisos en tu navegador." });
        }
      }
    } catch (err) {
      setFeedback({ type: "error", message: "Ocurrió un error al actualizar la suscripción." });
    } finally {
      setIsUpdatingPush(false);
    }
  };

  const handleSavePrefs = async () => {
    setIsSavingPrefs(true);
    setFeedback(null);
    try {
      await notificationsAPI.updatePreferences({
        medication_reminder: remindersEnabled,
        reminder_time: reminderTime,
        reminder_interval_minutes: reminderInterval
      });
      setFeedback({ type: "success", message: "Preferencias de recordatorio guardadas." });
      refetchPrefs();
    } catch (err) {
      setFeedback({ type: "error", message: "No se pudieron guardar las preferencias." });
    } finally {
      setIsSavingPrefs(false);
    }
  };

  const handleTestPush = async () => {
    setIsTestingPush(true);
    setFeedback(null);
    try {
      const response = await notificationsAPI.testPush();
      setFeedback({ type: "success", message: response.message || "Notificación de prueba enviada." });
    } catch (err: any) {
      setFeedback({
        type: "error",
        message: err?.response?.data?.detail || "Error al enviar la notificación de prueba. Asegúrate de tener las notificaciones activas."
      });
    } finally {
      setIsTestingPush(false);
    }
  };

  return (
    <div className="glass-card bg-white border border-slate-100 p-6 rounded-3xl shadow-sm relative overflow-hidden transition-all duration-300">
      <div className="absolute left-0 top-0 bottom-0 w-1.5 bg-indigo-500" />
      
      <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-6">
        <div className="space-y-4 max-w-lg">
          <div className="flex items-center gap-2.5">
            <div className="p-2 bg-indigo-50 text-indigo-600 rounded-xl">
              <Clock size={20} />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wider">Recordatorios Inteligentes</h3>
              <p className="text-[11px] text-slate-400 font-medium">Configura notificaciones web push para tus tomas</p>
            </div>
          </div>
          
          <p className="text-xs text-slate-500 leading-relaxed font-medium">
            Recibe recordatorios automáticos en este dispositivo para tomar tus dosis a tiempo y mantener un control estricto de tu terapia metabólica.
          </p>

          <div className="flex items-center gap-3 bg-slate-50 p-4 rounded-2xl border border-slate-100/50">
            <div className="flex-1">
              <p className="text-xs font-bold text-slate-700">Estado de Notificaciones</p>
              <p className="text-[10px] text-slate-400 font-medium mt-0.5">
                {isSubscribed ? "Suscripción activa en este navegador" : "Suscripción inactiva en este navegador"}
              </p>
            </div>
            
            <button
              onClick={handleTogglePush}
              disabled={isUpdatingPush || !isPushSupported}
              className={clsx(
                "px-4 py-2 rounded-xl font-bold text-xs shadow-sm transition-all duration-200 cursor-pointer disabled:opacity-50",
                isSubscribed 
                  ? "bg-slate-200 hover:bg-slate-300 text-slate-700" 
                  : "bg-indigo-600 hover:bg-indigo-700 text-white shadow-indigo-100"
              )}
            >
              {isUpdatingPush ? "Actualizando..." : isSubscribed ? "Desactivar" : "Activar"}
            </button>
          </div>
        </div>

        <div className="flex-1 w-full max-w-md space-y-4 bg-slate-50/50 p-5 rounded-2xl border border-slate-100">
          <h4 className="text-xs font-bold text-slate-700 uppercase tracking-widest px-1">Configuración de Alarma</h4>
          
          <div className="space-y-4">
            <label className="flex items-center justify-between p-3 bg-white rounded-xl border border-slate-100 cursor-pointer hover:bg-slate-50 transition-colors">
              <span className="text-xs font-semibold text-slate-700">Habilitar Recordatorios</span>
              <input
                type="checkbox"
                checked={remindersEnabled}
                onChange={(e) => setRemindersEnabled(e.target.checked)}
                className="w-4 h-4 rounded text-indigo-600 focus:ring-indigo-500 border-slate-300 cursor-pointer"
              />
            </label>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-[10px] font-bold text-slate-400 uppercase tracking-widest block mb-1 px-1">Hora de inicio</label>
                <input
                  type="time"
                  value={reminderTime}
                  onChange={(e) => setReminderTime(e.target.value)}
                  disabled={!remindersEnabled}
                  className="w-full p-2.5 bg-white border border-slate-200 focus:border-indigo-500 rounded-xl outline-none text-xs font-semibold text-slate-700 transition-all disabled:opacity-50"
                />
              </div>

              <div>
                <label className="text-[10px] font-bold text-slate-400 uppercase tracking-widest block mb-1 px-1">Repetición</label>
                <select
                  value={reminderInterval}
                  onChange={(e) => setReminderInterval(Number(e.target.value))}
                  disabled={!remindersEnabled}
                  className="w-full p-2.5 bg-white border border-slate-200 focus:border-indigo-500 rounded-xl outline-none text-xs font-semibold text-slate-700 transition-all disabled:opacity-50 appearance-none cursor-pointer"
                  style={{
                    backgroundImage: `url("data:image/svg+xml;utf8,<svg fill='%2364748b' height='24' viewBox='0 0 24 24' width='24' xmlns='http://www.w3.org/2000/svg'><path d='M7 10l5 5 5-5z'/></svg>")`,
                    backgroundPosition: 'right 8px center',
                    backgroundRepeat: 'no-repeat',
                    backgroundSize: '16px',
                    paddingRight: '28px'
                  }}
                >
                  <option value={60}>Cada 1 hora</option>
                  <option value={120}>Cada 2 horas</option>
                  <option value={180}>Cada 3 horas</option>
                  <option value={240}>Cada 4 horas</option>
                  <option value={360}>Cada 6 horas</option>
                  <option value={480}>Cada 8 horas</option>
                </select>
              </div>
            </div>

            <div className="flex gap-2.5 pt-2">
              <button
                onClick={handleSavePrefs}
                disabled={isSavingPrefs}
                className="flex-1 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold text-xs shadow-md shadow-indigo-100 hover:shadow-lg transition-all disabled:opacity-50 cursor-pointer"
              >
                {isSavingPrefs ? "Guardando..." : "Guardar Cambios"}
              </button>
              
              <button
                onClick={handleTestPush}
                disabled={isTestingPush || !isSubscribed}
                className="px-4 py-2.5 bg-slate-200 hover:bg-slate-300 text-slate-700 rounded-xl font-bold text-xs transition-all disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
                title={!isSubscribed ? "Activa las notificaciones en este navegador primero" : ""}
              >
                {isTestingPush ? "Probando..." : "Probar Push"}
              </button>
            </div>
          </div>
        </div>
      </div>

      {feedback && (
        <div 
          className={clsx(
            "mt-4 flex items-center gap-2 text-xs font-semibold rounded-lg p-2.5 animate-fade-in border",
            feedback.type === "success" 
              ? "text-emerald-600 bg-emerald-50 border-emerald-100" 
              : "text-rose-600 bg-rose-50 border-rose-100"
          )}
        >
          {feedback.type === "success" ? (
            <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-ping" />
          ) : (
            <AlertCircle size={14} />
          )}
          {feedback.message}
        </div>
      )}
    </div>
  );
}