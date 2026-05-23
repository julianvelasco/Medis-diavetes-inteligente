"use client";

import { LineChart as ChartIcon, TrendingUp, TrendingDown, Minus, Activity, Target, Zap } from "lucide-react";
import { GlucoseChart } from "./GlucoseChart";
import { clsx } from "clsx";

interface GlucoseData {
  timestamp: string;
  value: number;
  trend?: string;
}

interface GlucoseDashboardProps {
  data: GlucoseData[];
  tir?: number;
  avgGlucose?: number;
  estimatedHbA1c?: number;
  standardDeviation?: number;
}

export function GlucoseDashboard({
  data,
  tir,
  avgGlucose,
  estimatedHbA1c,
  standardDeviation,
}: GlucoseDashboardProps) {
  const getTrendIcon = (trend: string | undefined) => {
    if (!trend) return <Minus className="w-4 h-4" />;
    if (trend === "rising" || trend === "climbing") return <TrendingUp className="w-4 h-4" />;
    if (trend === "falling" || trend === "dropping") return <TrendingDown className="w-4 h-4" />;
    return <Minus className="w-4 h-4" />;
  };

  const lastReading = data[data.length - 1];

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Última Lectura */}
        <div className="p-5 rounded-2xl bg-white border border-slate-100 shadow-sm">
          <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-3">Último Valor</p>
          <div className="flex items-center justify-between">
            <div className="flex items-baseline gap-1">
              <span className="text-3xl font-bold text-slate-900 tracking-tight">
                {lastReading?.value ?? "--"}
              </span>
              <span className="text-xs font-medium text-slate-400">mg/dL</span>
            </div>
            <div className={clsx(
              "w-8 h-8 rounded-full flex items-center justify-center bg-opacity-10",
              getTrendColor(lastReading?.value).replace('text-', 'bg-').replace('text-', 'text-')
            )}>
              {getTrendIcon(lastReading?.trend)}
            </div>
          </div>
        </div>

        {/* TIR */}
        {tir !== undefined && (
          <div className="p-5 rounded-2xl bg-white border border-slate-100 shadow-sm">
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-3">TIR (70-180)</p>
            <div className="flex items-center justify-between gap-4">
              <span className="text-3xl font-bold text-slate-900 tracking-tight">{tir.toFixed(1)}%</span>
              <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
                <div
                  className={clsx(
                    "h-full rounded-full transition-all duration-1000",
                    tir >= 70 ? "bg-emerald-500" : tir >= 50 ? "bg-amber-500" : "bg-rose-500"
                  )}
                  style={{ width: `${Math.min(100, tir)}%` }}
                />
              </div>
            </div>
          </div>
        )}

        {/* Promedio */}
        {avgGlucose !== undefined && (
          <div className="p-5 rounded-2xl bg-white border border-slate-100 shadow-sm">
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-3">Promedio Diario</p>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-indigo-50 text-indigo-600 rounded-lg">
                <Activity size={18} />
              </div>
              <div className="flex items-baseline gap-1">
                <span className="text-3xl font-bold text-slate-900 tracking-tight">{avgGlucose.toFixed(0)}</span>
                <span className="text-xs font-medium text-slate-400">mg/dL</span>
              </div>
            </div>
          </div>
        )}

        {/* Variabilidad / SD */}
        {standardDeviation !== undefined && (
          <div className="p-5 rounded-2xl bg-white border border-slate-100 shadow-sm">
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-3">Variabilidad</p>
            <div className="flex items-center justify-between">
              <div className="flex items-baseline gap-1">
                <span className="text-3xl font-bold text-slate-900 tracking-tight">{standardDeviation.toFixed(1)}</span>
                <span className="text-xs font-medium text-slate-400">SD</span>
              </div>
              <span className={clsx(
                "px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wide",
                standardDeviation <= 36 ? "bg-emerald-50 text-emerald-700" :
                standardDeviation <= 54 ? "bg-amber-50 text-amber-700" :
                "bg-rose-50 text-rose-700"
              )}>
                {standardDeviation <= 36 ? "Baja" : standardDeviation <= 54 ? "Media" : "Alta"}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Gráfico principal */}
      <div className="p-6 rounded-3xl bg-slate-50 border border-slate-100">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-white rounded-xl shadow-sm text-teal-600">
              <ChartIcon size={18} />
            </div>
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Historial 24 Horas</h3>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mr-2">Rangos:</span>
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-1.5">
                <div className="w-2 h-2 rounded-full bg-emerald-500" />
                <span className="text-[10px] font-bold text-slate-600">En rango</span>
              </div>
              <div className="flex items-center gap-1.5">
                <div className="w-2 h-2 rounded-full bg-rose-500" />
                <span className="text-[10px] font-bold text-slate-600">Fuera de rango</span>
              </div>
            </div>
          </div>
        </div>
        <div className="h-[300px] w-full">
          <GlucoseChart data={data} period="24h" />
        </div>
      </div>
    </div>
  );
}

function getTrendColor(value: number | undefined) {
  if (value === undefined) return "text-slate-400";
  if (value < 70) return "text-blue-500";
  if (value > 180) return "text-rose-500";
  return "text-emerald-500";
}