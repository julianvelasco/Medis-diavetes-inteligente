"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { useNotificationStore, useGlucoseStore } from "@/store";
import { Activity, Droplets, Pill, Brain, Bell, LogOut, Menu, X, Home, Shield, User, Send } from "lucide-react";
import { useState, useEffect, useRef } from "react";
import { clsx } from "clsx";
import { aiAPI } from "@/lib/api";

const navItems = [
  { href: "/dashboard", label: "Inicio", icon: Home },
  { href: "/dashboard/glucose", label: "Glucosa", icon: Droplets },
  { href: "/dashboard/medications", label: "Medicación", icon: Pill },
  { href: "/dashboard/ai-insights", label: "Insights IA", icon: Brain },
  { href: "/dashboard/notifications", label: "Notificaciones", icon: Bell },
  { href: "/dashboard/consent", label: "Privacidad", icon: Shield },
];

export function MainLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const { unreadCount } = useNotificationStore();
  const { isLive } = useGlucoseStore();
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);

  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true); // eslint-disable-line react-hooks/set-state-in-effect
  }, []);

  if (!mounted) return null;

  return (
    <div className="flex min-h-screen bg-[var(--color-bg)]">
      {/* Sidebar */}
      <aside 
        className={clsx(
          "fixed inset-y-0 left-0 z-50 flex flex-col transition-all duration-300 ease-in-out border-r border-[var(--color-border)] bg-white",
          isSidebarOpen ? "w-64" : "w-20"
        )}
      >
        <div className="flex items-center gap-3 px-6 h-20 border-b border-[var(--color-border)]">
          <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-teal-600 text-white shrink-0">
            <Activity size={24} />
          </div>
          {isSidebarOpen && (
            <div className="overflow-hidden">
              <h1 className="text-lg font-bold text-teal-900 leading-tight truncate">Medi</h1>
              <p className="text-[10px] font-medium text-teal-600 uppercase tracking-wider">Empoderamiento</p>
            </div>
          )}
        </div>

        <nav className="flex-1 px-3 py-6 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={clsx(
                  "flex items-center gap-3 px-3 py-3 rounded-xl transition-all duration-200 group",
                  isActive 
                    ? "bg-teal-50 text-teal-700 font-semibold shadow-sm" 
                    : "text-slate-500 hover:bg-slate-50 hover:text-slate-900"
                )}
              >
                <Icon size={20} className={clsx(isActive ? "text-teal-600" : "text-slate-400 group-hover:text-slate-600")} />
                {isSidebarOpen && <span className="text-sm">{item.label}</span>}
                {item.href === "/dashboard/notifications" && unreadCount > 0 && (
                  <span className={clsx(
                    "flex items-center justify-center bg-red-500 text-white rounded-full text-[10px] font-bold",
                    isSidebarOpen ? "w-5 h-5 ml-auto" : "absolute top-2 right-2 w-4 h-4"
                  )}>
                    {unreadCount}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 mt-auto border-t border-[var(--color-border)]">
          <div className={clsx("flex items-center gap-3 p-2 mb-4", isSidebarOpen ? "" : "justify-center")}>
            <div className="flex items-center justify-center w-10 h-10 rounded-full bg-slate-100 text-slate-600">
              <User size={20} />
            </div>
            {isSidebarOpen && (
              <div className="overflow-hidden">
                <p className="text-sm font-semibold text-slate-900 truncate">{user?.full_name || "Usuario"}</p>
                <p className="text-xs text-slate-500 truncate">{user?.email}</p>
              </div>
            )}
          </div>
          <button
            onClick={logout}
            className={clsx(
              "flex items-center gap-3 px-3 py-3 rounded-xl transition-all duration-200 w-full text-slate-500 hover:bg-red-50 hover:text-red-600",
              isSidebarOpen ? "" : "justify-center"
            )}
          >
            <LogOut size={20} />
            {isSidebarOpen && <span className="text-sm font-medium">Cerrar sesión</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className={clsx(
        "flex-1 transition-all duration-300 ease-in-out",
        isSidebarOpen ? "ml-64" : "ml-20"
      )}>
        <header className="sticky top-0 z-40 bg-white/80 backdrop-blur-md border-b border-[var(--color-border)] h-20 flex items-center justify-between px-8">
          <div className="flex items-center gap-4">
            <button 
              onClick={() => setIsSidebarOpen(!isSidebarOpen)}
              className="p-2 rounded-lg hover:bg-slate-100 text-slate-500"
            >
              <Menu size={20} />
            </button>
            <h2 className="text-xl font-semibold text-slate-900">
              {navItems.find((n) => pathname.startsWith(n.href))?.label || "Dashboard"}
            </h2>
          </div>
          <div className="flex items-center gap-6">
            <div className="hidden md:flex flex-col items-end">
              <div className="flex items-center gap-2">
                {isLive && (
                  <div className="flex items-center gap-1.5 px-2 py-0.5 bg-rose-50 text-rose-600 rounded-md border border-rose-100 animate-pulse">
                    <div className="w-1.5 h-1.5 rounded-full bg-rose-600" />
                    <span className="text-[10px] font-bold uppercase tracking-widest">Live</span>
                  </div>
                )}
                <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Hoy</span>
              </div>
              <span className="text-sm font-semibold text-slate-900">
                {new Date().toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long" })}
              </span>
            </div>

            <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-teal-500 to-emerald-400 p-[2px]">
              <div className="w-full h-full rounded-full bg-white flex items-center justify-center overflow-hidden">
                <User size={20} className="text-teal-600" />
              </div>
            </div>
          </div>
        </header>

        <main className="p-8 animate-fade-in">
          {children}
        </main>
        <FloatingAIChat />
      </div>
    </div>
  );
}

interface Message {
  id: string;
  sender: "user" | "ai";
  text: string;
}

function FloatingAIChat() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      sender: "ai",
      text: "¡Hola! 👋 Soy tu asistente inteligente de Medi. Analizo tus tendencias y respondo tus dudas de salud metabólica en tiempo real. ¿De qué te gustaría hablar hoy?",
    },
  ]);
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    if (isOpen) {
      scrollToBottom();
    }
  }, [messages, isOpen]);

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userText = inputValue.trim();
    setInputValue("");
    const userMsgId = Date.now().toString();

    setMessages((prev) => [...prev, { id: userMsgId, sender: "user", text: userText }]);
    setIsLoading(true);

    try {
      const response = await aiAPI.insights(userText);
      const data = response.data;
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          sender: "ai",
          text: data.answer,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          sender: "ai",
          text: "Lo siento, en este momento no puedo procesar tu consulta. Inténtalo de nuevo más tarde.",
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={clsx(
          "fixed bottom-6 right-6 z-50 w-14 h-14 rounded-full flex items-center justify-center shadow-lg transition-all duration-300 transform active:scale-95",
          isOpen 
            ? "bg-slate-800 hover:bg-slate-900 text-white rotate-90" 
            : "bg-indigo-600 hover:bg-indigo-700 text-white shadow-indigo-200 hover:shadow-xl hover:scale-105"
        )}
        aria-label="Abrir chat de IA"
      >
        {isOpen ? <X size={24} /> : <Brain size={24} className="animate-pulse" />}
      </button>

      {isOpen && (
        <div className="fixed bottom-24 right-6 z-50 w-[calc(100vw-32px)] sm:w-[400px] h-[550px] max-h-[calc(100vh-120px)] bg-white border border-slate-100 rounded-3xl shadow-2xl flex flex-col overflow-hidden animate-fade-in">
          {/* Header */}
          <div className="px-5 py-4 border-b border-slate-100 bg-slate-50/50 flex items-center justify-between shrink-0">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-xl bg-indigo-600 text-white flex items-center justify-center shadow-md shadow-indigo-100 shrink-0">
                <Brain size={18} />
              </div>
              <div>
                <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">Asistente Medi</h3>
                <div className="flex items-center gap-1.5 mt-0.5">
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                  <span className="text-[9px] font-bold text-slate-400 uppercase tracking-widest">En línea</span>
                </div>
              </div>
            </div>
            <button 
              onClick={() => setIsOpen(false)}
              className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400 transition-colors"
            >
              <X size={16} />
            </button>
          </div>

          {/* Messages List */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4 bg-slate-50/30 flex flex-col">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={clsx(
                  "px-4 py-2.5 rounded-2xl max-w-[85%] text-xs shadow-sm leading-relaxed",
                  msg.sender === "user"
                    ? "bg-teal-600 text-white font-semibold self-end rounded-tr-none ml-auto"
                    : "bg-white border border-slate-100 text-slate-700 font-medium self-start rounded-tl-none mr-auto whitespace-pre-wrap"
                )}
              >
                {msg.text}
              </div>
            ))}
            {isLoading && (
              <div className="bg-white border border-slate-100 text-slate-700 font-medium px-4 py-2.5 rounded-2xl rounded-tl-none self-start mr-auto max-w-[85%] shadow-sm flex items-center gap-1">
                <div className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '0s' }} />
                <div className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '0.15s' }} />
                <div className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '0.3s' }} />
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Medical Disclaimer Banner */}
          <div className="px-5 py-2.5 bg-amber-50/50 border-t border-b border-amber-100 text-[10px] leading-relaxed text-amber-700 font-medium shrink-0 flex items-start gap-2">
            <span className="text-amber-500 shrink-0 font-bold">⚠️</span>
            <p className="italic">
              Esta información es educativa y no sustituye el diagnóstico ni tratamiento de tu médico.
            </p>
          </div>

          {/* Input Form */}
          <form onSubmit={handleSend} className="p-4 bg-white border-t border-slate-50 flex gap-2 shrink-0 items-center">
            <input
              type="text"
              placeholder="Pregúntame algo..."
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              disabled={isLoading}
              className="flex-1 px-4 py-2.5 bg-slate-50 hover:bg-slate-100/50 focus:bg-white border border-slate-200 focus:border-indigo-500 rounded-xl outline-none text-xs font-semibold text-slate-800 transition-all placeholder:text-slate-400"
            />
            <button
              type="submit"
              disabled={isLoading || !inputValue.trim()}
              className="p-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl shadow-md shadow-indigo-100 hover:shadow-lg transition-all flex items-center justify-center disabled:opacity-50 disabled:shadow-none shrink-0"
            >
              <Send size={15} />
            </button>
          </form>
        </div>
      )}
    </>
  );
}