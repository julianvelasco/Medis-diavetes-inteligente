"use client";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceArea,
  Area,
  AreaChart,
} from "recharts";
import { format } from "date-fns";
import { es } from "date-fns/locale";

interface GlucoseReading {
  timestamp: string;
  value: number;
  trend?: string;
}

interface GlucoseChartProps {
  data: GlucoseReading[];
  period?: "24h" | "7d" | "30d";
}

const THRESHOLDS = {
  critical_low: 54,
  warning_low: 70,
  warning_high: 180,
  critical_high: 250,
};

const getAlertLevel = (value: number) => {
  if (value < THRESHOLDS.critical_low) return "critical";
  if (value < THRESHOLDS.warning_low) return "warning_low";
  if (value > THRESHOLDS.warning_high) return value > THRESHOLDS.critical_high ? "critical" : "warning_high";
  return "normal";
};

const getLineColor = (value: number) => {
  const level = getAlertLevel(value);
  switch (level) {
    case "critical": return "#F43F5E"; // rose-500
    case "warning_low": case "warning_high": return "#F59E0B"; // amber-500
    default: return "#10B981"; // emerald-500
  }
};

import { Activity } from "lucide-react";

const CustomTooltip = ({ active, payload }: { active?: boolean; payload?: Array<{ value: number; payload: Record<string, unknown> }> }) => {
  if (active && payload && payload.length) {
    const value = payload[0].value;
    const color = getLineColor(value);
    const level = getAlertLevel(value);
    
    return (
      <div className="bg-white/90 backdrop-blur-md border border-slate-100 rounded-2xl p-4 shadow-xl">
        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">
          {format(new Date(payload[0].payload.timestamp as string), "d 'de' MMMM, HH:mm", { locale: es })}
        </p>
        <div className="flex items-baseline gap-1">
          <p className="text-2xl font-bold text-slate-900 leading-none">{value}</p>
          <p className="text-[10px] font-bold text-slate-400">mg/dL</p>
        </div>
        <div className="flex items-center gap-1.5 mt-2">
          <div className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: color }} />
          <p className="text-[10px] font-bold uppercase tracking-wider" style={{ color }}>
            {level === "normal" ? "En Rango" : level === "critical" ? "Crítico" : "Fuera de Rango"}
          </p>
        </div>
      </div>
    );
  }
  return null;
};

export function GlucoseChart({ data, period = "24h" }: GlucoseChartProps) {
  if (!data || data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-slate-400">
        <Activity size={40} className="mb-2 opacity-20" />
        <p className="text-sm font-medium">Sin datos disponibles</p>
      </div>
    );
  }

  const formattedData = data.map((reading) => ({
    ...reading,
    date: new Date(reading.timestamp),
    displayTime: format(new Date(reading.timestamp), period === "24h" ? "HH:mm" : "dd MMM", { locale: es }),
  }));

  const minValue = Math.min(...data.map((d) => d.value));
  const maxValue = Math.max(...data.map((d) => d.value));
  const yMin = Math.max(0, Math.floor(minValue / 10) * 10 - 20);
  const yMax = Math.min(400, Math.ceil(maxValue / 10) * 10 + 20);

  return (
    <div className="w-full h-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={formattedData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <defs>
            <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#0D9488" stopOpacity={0.1}/>
              <stop offset="95%" stopColor="#0D9488" stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid vertical={false} stroke="#E2E8F0" strokeDasharray="4 4" />
          <XAxis
            dataKey="displayTime"
            tick={{ fontSize: 10, fontWeight: 600, fill: "#94A3B8" }}
            tickLine={false}
            axisLine={false}
            dy={10}
          />
          <YAxis
            domain={[yMin, yMax]}
            tick={{ fontSize: 10, fontWeight: 600, fill: "#94A3B8" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => `${v}`}
          />
          <Tooltip 
            content={<CustomTooltip />} 
            cursor={{ stroke: "#0D9488", strokeWidth: 1, strokeDasharray: "4 4" }}
          />

          {/* Rango Crítico Bajo (<54 mg/dL) */}
          <ReferenceArea
            y1={yMin}
            y2={THRESHOLDS.critical_low}
            fill="#EF4444"
            fillOpacity={0.04}
          />
          {/* Rango Bajo / Alerta Baja (54-70 mg/dL) */}
          <ReferenceArea
            y1={THRESHOLDS.critical_low}
            y2={THRESHOLDS.warning_low}
            fill="#F59E0B"
            fillOpacity={0.04}
          />
          {/* Rango Objetivo (70-180 mg/dL) */}
          <ReferenceArea
            y1={THRESHOLDS.warning_low}
            y2={THRESHOLDS.warning_high}
            fill="#10B981"
            fillOpacity={0.04}
          />
          {/* Rango Alto / Alerta Alta (180-250 mg/dL) */}
          <ReferenceArea
            y1={THRESHOLDS.warning_high}
            y2={THRESHOLDS.critical_high}
            fill="#F59E0B"
            fillOpacity={0.03}
          />
          {/* Rango Crítico Alto (>250 mg/dL) */}
          <ReferenceArea
            y1={THRESHOLDS.critical_high}
            y2={yMax}
            fill="#EF4444"
            fillOpacity={0.03}
          />

          <Area
            type="monotone"
            dataKey="value"
            stroke="#0D9488"
            strokeWidth={3}
            fillOpacity={1}
            fill="url(#colorValue)"
            animationDuration={1500}
            activeDot={{ r: 6, fill: "#0D9488", stroke: "white", strokeWidth: 2 }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}