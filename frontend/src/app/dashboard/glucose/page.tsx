"use client";
import { useState } from "react";
import { ProtectedRoute } from "@/components/ui/ProtectedRoute";
import { MainLayout } from "@/components/ui/MainLayout";
import { useGlucose } from "@/hooks/useGlucose";
import { glucoseAPI } from "@/lib/api";
import { Plus, TrendingUp, TrendingDown, Minus, Droplets, Calendar, Clock, ChevronDown, CheckCircle2, AlertCircle, X, Activity } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { GlucoseDashboard } from "@/components/GlucoseDashboard";
import { clsx } from "clsx";

const MEAL_OPTIONS = [
  { value: "fasting", label: "En ayunas" },
  { value: "preprandial", label: "Preprandial (antes de comer)" },
  { value: "postprandial", label: "Postprandial (después de comer)" },
  { value: "bedtime", label: "Hora de dormir" },
];

interface StatCardProps {
  title: string;
  value: string | number;
  unit: string;
  icon: React.ElementType;
  colorClass: string;
}

function StatCard({ title, value, unit, icon: Icon, colorClass }: StatCardProps) {
  return (
    <div className="glass-card flex items-center gap-4 group hover:scale-[1.02] transition-all duration-300">
      <div className={clsx("p-3 rounded-2xl", colorClass)}>
        <Icon size={24} className="text-white" />
      </div>
      <div>
        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">{title}</p>
        <div className="flex items-baseline gap-1">
          <p className="text-xl font-bold text-slate-900">{value}</p>
          <p className="text-[10px] font-medium text-slate-400">{unit}</p>
        </div>
      </div>
    </div>
  );
}

export default function GlucosePage() {
  const { latestGlucose, history, addReading, isAdding, targetMin, targetMax } = useGlucose();
  const [showForm, setShowForm] = useState(false);
  const [value, setValue] = useState("");
  const [mealContext, setMealContext] = useState("");
  const [submitError, setSubmitError] = useState("");
  const [success, setSuccess] = useState(false);

  const trendsQuery = useQuery({
    queryKey: ["glucose-trends"],
    queryFn: async () => {
      const response = await glucoseAPI.trends(14);
      return response.data;
    },
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitError("");
    const numValue = parseFloat(value);
    if (isNaN(numValue) || numValue < 20 || numValue > 600) {
      setSubmitError("El valor debe estar entre 20 y 600 mg/dL");
      return;
    }
    try {
      await addReading(numValue, mealContext || undefined);
      setSuccess(true);
      setValue("");
      setMealContext("");
      setTimeout(() => {
        setSuccess(false);
        setShowForm(false);
      }, 2000);
    } catch {
      setSubmitError("Error al guardar la lectura. Intenta de nuevo.");
    }
  };

  const chartData = history.map((h) => ({
    timestamp: h.datetime,
    value: h.value,
  }));

  const dailyStats = trendsQuery.data?.daily_statistics;
  const tir = trendsQuery.data?.time_in_range_70_180;
  const avgGlucose = trendsQuery.data?.daily_statistics?.length
    ? trendsQuery.data.daily_statistics.reduce((sum: number, d: { mean: number }) => sum + d.mean, 0) / trendsQuery.data.daily_statistics.length
    : undefined;

  return (
    <ProtectedRoute>
      <MainLayout>
        <div className="max-w-6xl mx-auto space-y-10">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div>
              <h1 className="text-3xl font-bold text-slate-900 tracking-tight">Registro de Glucosa</h1>
              <div className="flex items-center gap-2 mt-2">
                <span className="text-xs font-semibold text-slate-500">Rango Objetivo:</span>
                <span className="px-2 py-0.5 bg-teal-50 text-teal-700 rounded-md text-xs font-bold border border-teal-100">
                  {targetMin} — {targetMax} mg/dL
                </span>
              </div>
            </div>
            <button
              onClick={() => setShowForm(true)}
              className="btn-primary flex items-center justify-center gap-2 px-6 py-3"
            >
              <Plus size={18} />
              Nueva lectura
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
            <StatCard 
              title="Lecturas Totales" 
              value={history.length} 
              unit="registros" 
              icon={Droplets} 
              colorClass="bg-teal-500 shadow-teal-200" 
            />
            <StatCard 
              title="Promedio (14d)" 
              value={avgGlucose ? Math.round(avgGlucose) : "—"} 
              unit="mg/dL" 
              icon={TrendingUp} 
              colorClass="bg-indigo-500 shadow-indigo-200" 
            />
            <StatCard 
              title="Rango (14d)" 
              value={dailyStats?.length ? `${Math.min(...dailyStats.map((d: { min: number }) => d.min))} - ${Math.max(...dailyStats.map((d: { max: number }) => d.max))}` : "—"} 
              unit="mg/dL" 
              icon={TrendingDown} 
              colorClass="bg-rose-500 shadow-rose-200" 
            />
          </div>

          {chartData.length > 0 && (
            <div className="glass-card p-8">
              <h2 className="text-lg font-bold text-slate-900 mb-6 flex items-center gap-2">
                <Activity className="text-teal-600" size={20} />
                Análisis de Tendencias
              </h2>
              <GlucoseDashboard
                data={chartData}
                tir={tir}
                avgGlucose={avgGlucose}
              />
            </div>
          )}

          <div className="glass-card overflow-hidden">
            <div className="px-8 py-6 border-b border-slate-100 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">Historial Detallado</h2>
              <div className="flex items-center gap-2 bg-slate-50 p-1 rounded-lg">
                <button className="px-3 py-1.5 bg-white shadow-sm rounded-md text-[10px] font-bold text-slate-900 uppercase tracking-wider">Todo</button>
                <button className="px-3 py-1.5 text-[10px] font-bold text-slate-400 uppercase tracking-wider hover:text-slate-600">7 Días</button>
                <button className="px-3 py-1.5 text-[10px] font-bold text-slate-400 uppercase tracking-wider hover:text-slate-600">30 Días</button>
              </div>
            </div>
            
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="bg-slate-50/50">
                    <th className="px-8 py-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest">Fecha y Hora</th>
                    <th className="px-8 py-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest text-right">Valor</th>
                    <th className="px-8 py-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest text-center">Contexto</th>
                    <th className="px-8 py-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest text-center">Estado</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-50">
                  {history.map((h, i) => {
                    const isInRange = h.value >= targetMin && h.value <= targetMax;
                    const alertLevel = h.alert || "normal";
                    return (
                      <tr key={i} className="group hover:bg-slate-50/50 transition-colors">
                        <td className="px-8 py-4">
                          <div className="flex items-center gap-3">
                            <div className="w-9 h-9 rounded-xl bg-slate-50 flex items-center justify-center text-slate-400 group-hover:bg-white group-hover:text-teal-600 transition-colors">
                              <Calendar size={16} />
                            </div>
                            <div>
                              <p className="text-sm font-semibold text-slate-700">
                                {new Date(h.datetime).toLocaleDateString("es-ES", { day: "2-digit", month: "long", year: "numeric" })}
                              </p>
                              <p className="text-[10px] text-slate-400 font-medium flex items-center gap-1">
                                <Clock size={10} />
                                {new Date(h.datetime).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" })}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="px-8 py-4 text-right">
                          <span className={clsx("text-lg font-bold tracking-tight", isInRange ? "text-teal-600" : "text-rose-600")}>
                            {h.value}
                          </span>
                          <span className="text-[10px] font-medium text-slate-400 ml-1">mg/dL</span>
                        </td>
                        <td className="px-8 py-4 text-center">
                          <span className="px-2.5 py-1 bg-slate-100 text-slate-600 rounded-md text-[10px] font-bold uppercase tracking-wide">
                            {MEAL_OPTIONS.find(m => m.value === h.meal_context)?.label || "—"}
                          </span>
                        </td>
                        <td className="px-8 py-4 text-center">
                          <span className={clsx(
                            "inline-flex items-center gap-1 px-3 py-1 rounded-full text-[10px] font-bold border tracking-wide uppercase",
                            alertLevel === "normal" ? "bg-emerald-50 text-emerald-700 border-emerald-100" : 
                            alertLevel === "warning" ? "bg-amber-50 text-amber-700 border-amber-100" : 
                            "bg-rose-50 text-rose-700 border-rose-100"
                          )}>
                            {alertLevel}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Modal Form */}
        {showForm && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fade-in">
            <div className="bg-white rounded-3xl w-full max-w-md shadow-2xl overflow-hidden animate-fade-in">
              <div className="p-8 pb-4 flex items-center justify-between">
                <h3 className="text-xl font-bold text-slate-900">Nueva Medición</h3>
                <button onClick={() => setShowForm(false)} className="p-2 hover:bg-slate-100 rounded-full text-slate-400 transition-colors">
                  <X size={20} />
                </button>
              </div>

              <form onSubmit={handleSubmit} className="p-8 pt-4 space-y-6">
                {submitError && (
                  <div className="flex items-center gap-2 p-4 bg-rose-50 text-rose-700 rounded-2xl border border-rose-100 text-sm font-medium">
                    <AlertCircle size={18} />
                    {submitError}
                  </div>
                )}
                
                {success && (
                  <div className="flex items-center gap-2 p-4 bg-emerald-50 text-emerald-700 rounded-2xl border border-emerald-100 text-sm font-medium">
                    <CheckCircle2 size={18} />
                    Lectura guardada con éxito
                  </div>
                )}

                <div className="space-y-4">
                  <div>
                    <label className="text-[11px] font-bold text-slate-400 uppercase tracking-widest block mb-2 px-1">Valor de glucosa (mg/dL)</label>
                    <div className="relative">
                      <input
                        type="number"
                        className="w-full text-4xl font-bold p-6 bg-slate-50 border-2 border-transparent focus:border-teal-500 focus:bg-white rounded-2xl transition-all outline-none text-slate-900 pr-24"
                        value={value}
                        onChange={(e) => setValue(e.target.value)}
                        placeholder="000"
                        min="20"
                        max="600"
                        required
                        autoFocus
                      />
                      <span className="absolute right-6 top-1/2 -translate-y-1/2 text-sm font-bold text-slate-400 uppercase">mg/dL</span>
                    </div>
                  </div>

                  <div>
                    <label className="text-[11px] font-bold text-slate-400 uppercase tracking-widest block mb-2 px-1">Contexto de la toma</label>
                    <div className="relative">
                      <select 
                        className="w-full p-4 bg-slate-50 border-2 border-transparent focus:border-teal-500 focus:bg-white rounded-2xl transition-all outline-none text-sm font-semibold text-slate-700 appearance-none pr-12"
                        value={mealContext} 
                        onChange={(e) => setMealContext(e.target.value)}
                      >
                        <option value="">Seleccionar contexto...</option>
                        {MEAL_OPTIONS.map((o) => (
                          <option key={o.value} value={o.value}>{o.label}</option>
                        ))}
                      </select>
                      <ChevronDown size={18} className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
                    </div>
                  </div>
                </div>

                <div className="flex gap-3 pt-4">
                  <button type="submit" disabled={isAdding} className="btn-primary flex-1 py-4 text-base shadow-xl disabled:opacity-50">
                    {isAdding ? "Guardando..." : "Guardar Registro"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </MainLayout>
    </ProtectedRoute>
  );
}