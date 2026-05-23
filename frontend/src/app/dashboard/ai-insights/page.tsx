"use client";
import { ProtectedRoute } from "@/components/ui/ProtectedRoute";
import { MainLayout } from "@/components/ui/MainLayout";
import { useQuery, useMutation } from "@tanstack/react-query";
import { aiAPI } from "@/lib/api";
import { useState } from "react";
import { Brain, Send, AlertCircle, MessageSquare, Sparkles, AlertTriangle, ShieldCheck, Activity } from "lucide-react";
import { clsx } from "clsx";

export default function AIInsightsPage() {
  const [question, setQuestion] = useState("");
  const [response, setResponse] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { data: summary } = useQuery({
    queryKey: ["ai-summary"],
    queryFn: async () => {
      const response = await aiAPI.summary();
      return response.data;
    },
  });

  const insightsMutation = useMutation({
    mutationFn: async (q: string) => {
      const response = await aiAPI.insights(q);
      return response.data;
    },
    onSuccess: (res) => {
      setResponse(res.answer);
      setLoading(false);
    },
    onError: () => setLoading(false),
  });

  const handleAsk = () => {
    if (!question.trim()) return;
    setLoading(true);
    setResponse(null);
    insightsMutation.mutate(question);
  };

  const suggestions = [
    "¿Cómo puedo mejorar mi control glucémico?",
    "¿Qué patrones observa en mis lecturas?",
    "¿Qué debería hacer antes de ejercicio?",
    "¿Qué tan bien estoy manejando mi diabetes?",
  ];

  return (
    <ProtectedRoute>
      <MainLayout>
        <div className="max-w-4xl mx-auto space-y-10">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-slate-900 tracking-tight flex items-center gap-3">
                <div className="p-2 bg-indigo-600 text-white rounded-xl shadow-lg shadow-indigo-100">
                  <Brain size={28} />
                </div>
                Insights de IA
              </h1>
              <p className="text-slate-500 mt-2 font-medium">
                Análisis inteligente impulsado por Claude para optimizar tu salud metabólica.
              </p>
            </div>
          </div>

          {/* Clinical Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="glass-card bg-indigo-50 border-indigo-100">
              <p className="text-[10px] font-bold text-indigo-400 uppercase tracking-widest mb-2">HbA1c Estimado</p>
              <div className="flex items-baseline gap-1">
                <span className="text-3xl font-bold text-indigo-600">{summary?.estimated_hba1c || "—"}</span>
                <span className="text-sm font-bold text-indigo-400">%</span>
              </div>
            </div>
            <div className="glass-card bg-emerald-50 border-emerald-100">
              <p className="text-[10px] font-bold text-emerald-400 uppercase tracking-widest mb-2">Time in Range</p>
              <div className="flex items-baseline gap-1">
                <span className="text-3xl font-bold text-emerald-600">
                  {summary?.alert_summary && summary?.readings_count
                    ? Math.round((summary.alert_summary.normal / summary.readings_count) * 100)
                    : "—"}
                </span>
                <span className="text-sm font-bold text-emerald-400">%</span>
              </div>
            </div>
            <div className="glass-card bg-slate-50 border-slate-200">
              <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Total Lecturas</p>
              <div className="flex items-baseline gap-1">
                <span className="text-3xl font-bold text-slate-700">{summary?.readings_count ?? "0"}</span>
                <span className="text-xs font-bold text-slate-400 ml-1">puntos</span>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            <div className="lg:col-span-1 space-y-6">
              <div className="glass-card bg-white">
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-4">Sugerencias</h3>
                <div className="flex flex-col gap-2">
                  {suggestions.map((s, i) => (
                    <button
                      key={i}
                      onClick={() => { setQuestion(s); }}
                      className="text-left text-xs font-medium p-3 rounded-xl border border-slate-100 hover:border-indigo-200 hover:bg-indigo-50 transition-all text-slate-600"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
              
              <div className="p-6 rounded-2xl bg-amber-50 border border-amber-100 space-y-3">
                <div className="flex items-center gap-2 text-amber-700">
                  <AlertTriangle size={16} />
                  <span className="text-xs font-bold uppercase tracking-wider">Aviso Médico</span>
                </div>
                <p className="text-[10px] leading-relaxed text-amber-600 font-medium italic">
                  Esta información es generada por IA y solo para fines educativos. No reemplaza el consejo médico profesional.
                </p>
              </div>
            </div>

            <div className="lg:col-span-3 space-y-6">
              <div className="glass-card min-h-[400px] flex flex-col bg-white overflow-hidden p-0 border-slate-100 shadow-xl">
                {/* Chat Header */}
                <div className="px-8 py-4 border-b border-slate-50 bg-slate-50/50 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                    <span className="text-xs font-bold text-slate-600 uppercase tracking-widest">Asistente Clínico Activo</span>
                  </div>
                  <Sparkles size={16} className="text-indigo-400" />
                </div>

                {/* Chat Area */}
                <div className="flex-1 p-8 space-y-6 overflow-y-auto">
                  {!response && !loading && (
                    <div className="flex flex-col items-center justify-center h-full text-center py-12">
                      <div className="w-20 h-20 bg-indigo-50 rounded-full flex items-center justify-center text-indigo-400 mb-6">
                        <MessageSquare size={32} />
                      </div>
                      <h3 className="text-lg font-bold text-slate-900">¿En qué puedo ayudarte hoy?</h3>
                      <p className="text-sm text-slate-400 mt-1 max-w-xs mx-auto">
                        Pregúntame sobre tus patrones de glucosa, ejercicio o nutrición.
                      </p>
                    </div>
                  )}

                  {loading && (
                    <div className="flex flex-col items-center justify-center h-full py-12 animate-pulse">
                      <div className="flex gap-2 mb-4">
                        <div className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '0s' }} />
                        <div className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '0.2s' }} />
                        <div className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '0.4s' }} />
                      </div>
                      <p className="text-sm font-bold text-indigo-400 uppercase tracking-widest">Analizando lecturas...</p>
                    </div>
                  )}

                  {response && (
                    <div className="space-y-6 animate-fade-in">
                      <div className="flex items-start gap-4">
                        <div className="w-10 h-10 rounded-xl bg-indigo-600 flex items-center justify-center text-white shrink-0 shadow-lg shadow-indigo-100">
                          <Brain size={20} />
                        </div>
                        <div className="flex-1 space-y-4">
                          <div className="prose prose-slate max-w-none text-slate-700 text-sm leading-relaxed whitespace-pre-wrap">
                            {response}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* Input Area */}
                <div className="p-6 bg-slate-50 border-t border-slate-100">
                  <div className="relative flex gap-3">
                    <input
                      className="w-full pl-6 pr-16 py-4 bg-white border-2 border-transparent focus:border-indigo-500 rounded-2xl shadow-sm outline-none text-sm font-medium transition-all placeholder:text-slate-400"
                      value={question}
                      onChange={(e) => setQuestion(e.target.value)}
                      onKeyDown={(e) => e.key === "Enter" && handleAsk()}
                      placeholder="Escribe tu consulta sobre salud..."
                    />
                    <button 
                      onClick={handleAsk} 
                      disabled={loading || !question.trim()}
                      className="absolute right-2 top-1/2 -translate-y-1/2 p-3 bg-indigo-600 text-white rounded-xl shadow-lg shadow-indigo-200 hover:bg-indigo-700 transition-all disabled:opacity-50 disabled:shadow-none"
                    >
                      <Send size={18} />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </MainLayout>
    </ProtectedRoute>
  );
}