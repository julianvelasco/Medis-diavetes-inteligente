"use client";
import { useState } from "react";
import { ProtectedRoute } from "@/components/ui/ProtectedRoute";
import { MainLayout } from "@/components/ui/MainLayout";
import { useGlucose } from "@/hooks/useGlucose";
import { useAuthStore } from "@/store";
import { Droplets, TrendingUp, TrendingDown, Minus, AlertTriangle, Zap, Target, ArrowRight, Calendar, Clock, Activity, Brain } from "lucide-react";
import { clsx } from "clsx";

function AlertBadge({ level }: { level: string }) {
  const config = {
    normal: { bg: "bg-emerald-50", text: "text-emerald-700", border: "border-emerald-200", icon: Target, label: "Normal" },
    warning: { bg: "bg-amber-50", text: "text-amber-700", border: "border-amber-200", icon: AlertTriangle, label: "ALERTA" },
    critical: { bg: "bg-rose-50", text: "text-rose-700", border: "border-rose-200", icon: Zap, label: "CRÍTICO" },
  };
  const { bg, text, border, icon: Icon, label } = config[level as keyof typeof config] || config.normal;
  
  return (
    <span className={clsx("inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[10px] font-bold border tracking-wide uppercase", bg, text, border)}>
      <Icon size={12} />
      {label}
    </span>
  );
}

interface SummaryCardProps {
  title: string;
  value: string | number;
  unit?: string;
  subtitle: string | React.ReactNode;
  icon: React.ElementType;
  colorClass: string;
  trend?: {
    icon: React.ElementType;
    label: string;
    color: string;
  };
}

function SummaryCard({ title, value, unit, subtitle, icon: Icon, colorClass, trend }: SummaryCardProps) {
  return (
    <div className="glass-card group hover:shadow-lg transition-all duration-300 overflow-hidden relative">
      <div className={clsx("absolute top-0 right-0 w-24 h-24 -mr-8 -mt-8 rounded-full opacity-10 transition-transform duration-500 group-hover:scale-110", colorClass)} />
      
      <div className="relative z-10">
        <div className="flex items-center justify-between mb-4">
          <p className="text-[11px] font-bold text-slate-400 uppercase tracking-widest">{title}</p>
          <div className={clsx("p-2 rounded-lg", colorClass.replace('bg-', 'bg-opacity-10 text-'))}>
            <Icon size={20} />
          </div>
        </div>
        
        <div className="flex items-baseline gap-2 mb-1">
          <span className="text-4xl font-bold text-slate-900 tracking-tight">{value}</span>
          {unit && <span className="text-sm font-medium text-slate-400">{unit}</span>}
        </div>
        
        {trend && (
          <div className="flex items-center gap-1.5 mt-2">
            <trend.icon size={14} className={trend.color} />
            <span className={clsx("text-xs font-semibold", trend.color)}>{trend.label}</span>
          </div>
        )}
        
        <p className="text-xs text-slate-400 mt-2 font-medium">{subtitle}</p>
      </div>
    </div>
  );
}

function QuickAddGlucoseCard() {
  const { addReading, isAdding } = useGlucose();
  const [value, setValue] = useState("");
  const [mealContext, setMealContext] = useState("fasting");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(false);

    const numValue = parseFloat(value);
    if (isNaN(numValue) || numValue <= 0 || numValue > 600) {
      setError("Por favor ingresa un valor de glucosa válido entre 1 y 600 mg/dL.");
      return;
    }

    try {
      await addReading(numValue, mealContext);
      setSuccess(true);
      setValue("");
      setTimeout(() => setSuccess(false), 3000);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Error al registrar la lectura. Inténtalo de nuevo.");
    }
  };

  return (
    <div className="glass-card mb-8 bg-white/80 border border-slate-100 relative overflow-hidden transition-all duration-300 shadow-sm hover:shadow-md p-5 rounded-2xl animate-fade-in">
      <div className="absolute left-0 top-0 bottom-0 w-1.5 bg-teal-500" />
      
      <form onSubmit={handleSubmit} className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex items-center gap-3 shrink-0">
          <div className="p-2 bg-teal-50 text-teal-600 rounded-xl">
            <Droplets size={20} className="animate-pulse" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wider">Registro Rápido</h3>
            <p className="text-[11px] text-slate-400 font-medium">Añade tu nivel de glucosa actual</p>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 flex-1 max-w-2xl">
          <div className="relative flex-1">
            <input
              type="number"
              placeholder="Valor de glucosa"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              disabled={isAdding}
              className="w-full pl-4 pr-16 py-2.5 bg-slate-50 border border-slate-200 focus:border-teal-500 rounded-xl outline-none text-sm font-semibold text-slate-800 transition-all placeholder:text-slate-400"
            />
            <span className="absolute right-4 top-1/2 -translate-y-1/2 text-xs font-bold text-slate-400">
              mg/dL
            </span>
          </div>

          <div className="flex-1">
            <select
              value={mealContext}
              onChange={(e) => setMealContext(e.target.value)}
              disabled={isAdding}
              className="w-full px-4 py-2.5 bg-slate-50 border border-slate-200 focus:border-teal-500 rounded-xl outline-none text-sm font-semibold text-slate-700 transition-all appearance-none cursor-pointer"
              style={{
                backgroundImage: `url("data:image/svg+xml;utf8,<svg fill='%2364748b' height='24' viewBox='0 0 24 24' width='24' xmlns='http://www.w3.org/2000/svg'><path d='M7 10l5 5 5-5z'/></svg>")`,
                backgroundPosition: 'right 12px center',
                backgroundRepeat: 'no-repeat',
                backgroundSize: '18px',
                paddingRight: '36px'
              }}
            >
              <option value="fasting">En ayunas</option>
              <option value="preprandial">Antes de comer (Preprandial)</option>
              <option value="postprandial">Después de comer (Postprandial)</option>
              <option value="bedtime">Antes de dormir</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={isAdding || !value}
            className="sm:w-32 py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-xl font-bold text-sm shadow-md shadow-teal-100 hover:shadow-lg transition-all flex items-center justify-center gap-1.5 disabled:opacity-50 disabled:shadow-none"
          >
            {isAdding ? (
              <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin" />
            ) : (
              "Registrar"
            )}
          </button>
        </div>
      </form>

      {error && (
        <div className="mt-3 flex items-center gap-2 text-xs font-semibold text-rose-600 bg-rose-50 border border-rose-100 rounded-lg p-2.5 animate-fade-in">
          <AlertTriangle size={14} />
          {error}
        </div>
      )}
      {success && (
        <div className="mt-3 flex items-center gap-2 text-xs font-semibold text-emerald-600 bg-emerald-50 border border-emerald-100 rounded-lg p-2.5 animate-fade-in">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-ping" />
          ¡Lectura registrada con éxito! Tus métricas se han actualizado.
        </div>
      )}
    </div>
  );
}

function DashboardContent() {
  const { user } = useAuthStore();
  const { latestGlucose, latestAlert, history, trendsData, historyLoading } = useGlucose();

  const getTrend = () => {
    if (history.length < 2) return { icon: Minus, label: "Estable", color: "text-slate-400" };
    const recent = history.slice(0, 5).map((h) => h.value);
    const avg = recent.reduce((a, b) => a + b, 0) / recent.length;
    const older = history.slice(5, 10).map((h) => h.value);
    if (older.length === 0) return { icon: Minus, label: "Estable", color: "text-slate-400" };
    const olderAvg = older.reduce((a, b) => a + b, 0) / older.length;
    const diff = avg - olderAvg;
    if (diff > 10) return { icon: TrendingUp, label: `+${Math.round(diff)} mg/dL`, color: "text-rose-500" };
    if (diff < -10) return { icon: TrendingDown, label: `${Math.round(diff)} mg/dL`, color: "text-emerald-500" };
    return { icon: Minus, label: "Estable", color: "text-emerald-500" };
  };

  const trend = getTrend();

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-10">
        <h1 className="text-3xl font-bold text-slate-900 tracking-tight">
          Hola, {user?.full_name?.split(" ")[0] || "bienvenido"} 👋
        </h1>
        <p className="text-slate-500 mt-1 font-medium">
          Aquí tienes un resumen detallado de tu salud metabólica hoy.
        </p>
      </div>

      <QuickAddGlucoseCard />

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-10">
        <SummaryCard 
          title="Última lectura"
          value={latestGlucose !== null ? latestGlucose : "—"}
          unit="mg/dL"
          subtitle={latestAlert ? <AlertBadge level={latestAlert} /> : "Dentro del rango objetivo"}
          icon={Droplets}
          colorClass="bg-teal-500"
        />
        
        <SummaryCard 
          title="Tendencia Actual"
          value={trend.label.split(' ')[0]}
          unit={trend.label.split(' ')[1] || ""}
          subtitle="Basado en últimas 10 lecturas"
          icon={trend.icon}
          colorClass="bg-indigo-500"
          trend={trend}
        />

        <SummaryCard 
          title="HbA1c Estimado"
          value={trendsData?.estimated_hba1c || "—"}
          unit="%"
          subtitle="Basado en promedio de lecturas"
          icon={Activity}
          colorClass="bg-amber-500"
        />

        <SummaryCard 
          title="Time In Range"
          value={trendsData?.time_in_range_70_180 || "—"}
          unit="%"
          subtitle="Objetivo: > 70% del tiempo"
          icon={Target}
          colorClass="bg-emerald-500"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2">
          <div className="glass-card">
            <div className="flex items-center justify-between mb-8">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Historial Reciente</h2>
                <p className="text-xs text-slate-400 font-medium mt-0.5">Tus últimas 5 mediciones de glucosa</p>
              </div>
              <a href="/dashboard/glucose" className="flex items-center gap-1.5 text-xs font-bold text-teal-600 hover:text-teal-700 transition-colors uppercase tracking-wider">
                Ver historial completo
                <ArrowRight size={14} />
              </a>
            </div>

            {historyLoading ? (
              <div className="flex flex-col items-center justify-center py-12">
                <div className="w-8 h-8 border-4 border-teal-100 border-t-teal-500 rounded-full animate-spin mb-4" />
                <p className="text-sm font-medium text-slate-400">Cargando lecturas...</p>
              </div>
            ) : history.length === 0 ? (
              <div className="text-center py-12">
                <div className="w-16 h-16 bg-slate-50 rounded-full flex items-center justify-center mx-auto mb-4">
                  <Droplets className="text-slate-300" size={32} />
                </div>
                <p className="text-slate-500 font-medium">No tienes lecturas registradas.</p>
                <a href="/dashboard/glucose" className="text-teal-600 font-bold text-sm mt-2 inline-block">
                  Registra tu primera lectura
                </a>
              </div>
            ) : (
              <div className="overflow-hidden">
                <table className="w-full text-left">
                  <thead>
                    <tr className="border-b border-slate-100">
                      <th className="pb-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest">Fecha y Hora</th>
                      <th className="pb-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest text-right">Valor</th>
                      <th className="pb-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest text-center">Estado</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-50">
                    {history.slice(0, 5).map((h, i) => (
                      <tr key={i} className="group hover:bg-slate-50/50 transition-colors">
                        <td className="py-4">
                          <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-lg bg-slate-50 flex items-center justify-center text-slate-400">
                              <Calendar size={14} />
                            </div>
                            <div>
                              <p className="text-sm font-semibold text-slate-700">
                                {new Date(h.datetime).toLocaleDateString("es-ES", { day: "2-digit", month: "short" })}
                              </p>
                              <p className="text-[10px] text-slate-400 font-medium flex items-center gap-1">
                                <Clock size={10} />
                                {new Date(h.datetime).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" })}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="py-4 text-right">
                          <span className="text-base font-bold text-slate-900">{h.value}</span>
                          <span className="text-[10px] font-medium text-slate-400 ml-1">mg/dL</span>
                        </td>
                        <td className="py-4 text-center">
                          <AlertBadge level={h.alert} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-1">
          <div className="glass-card h-full bg-gradient-to-br from-indigo-600 to-violet-700 text-white border-none">
            <div className="flex items-center gap-2 mb-6">
              <div className="p-2 bg-white/20 rounded-lg">
                <Brain size={20} />
              </div>
              <h2 className="text-lg font-bold">Insights de IA</h2>
            </div>
            
            <p className="text-indigo-100 text-sm leading-relaxed mb-6 font-medium">
              Nuestro algoritmo analiza tus patrones diarios para darte recomendaciones personalizadas.
            </p>
            
            <div className="space-y-4 mb-8">
              <div className="bg-white/10 p-4 rounded-xl border border-white/10 backdrop-blur-sm">
                <p className="text-[10px] font-bold text-indigo-200 uppercase tracking-widest mb-1">Dato del día</p>
                <p className="text-sm font-semibold">Tu glucosa ha estado estable las últimas 4 horas.</p>
              </div>
              <div className="bg-white/10 p-4 rounded-xl border border-white/10 backdrop-blur-sm">
                <p className="text-[10px] font-bold text-indigo-200 uppercase tracking-widest mb-1">Sugerencia</p>
                <p className="text-sm font-semibold">Mantén tu nivel de actividad para el almuerzo.</p>
              </div>
            </div>
            
            <a 
              href="/dashboard/ai-insights" 
              className="flex items-center justify-center gap-2 w-full py-3 bg-white text-indigo-600 rounded-xl font-bold text-sm shadow-lg hover:bg-indigo-50 transition-colors"
            >
              Ver reporte completo
              <ArrowRight size={16} />
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <ProtectedRoute>
      <MainLayout>
        <DashboardContent />
      </MainLayout>
    </ProtectedRoute>
  );
}