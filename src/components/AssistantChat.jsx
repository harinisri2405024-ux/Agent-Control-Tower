import { useEffect, useRef, useState } from "react";
import { Bot, Send, Sparkles, X } from "lucide-react";
import { assistantSuggestions } from "../data/demoData.js";
import { askAssistant } from "../services/apiClient.js";

function TypingDots() {
  return (
    <span className="inline-flex items-center gap-1 py-1">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent-violet"
          style={{ animationDelay: `${i * 150}ms` }}
        />
      ))}
    </span>
  );
}

export default function AssistantChat({ open, onOpen, onClose }) {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hello! I'm NEXUS AI, your workflow assistant. Ask me about agent progress, failures, impact or costs.",
    },
  ]);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, typing]);

  const send = async (text) => {
    const question = text.trim();
    if (!question || typing) return;
    setMessages((prev) => [...prev, { role: "user", text: question }]);
    setInput("");
    setTyping(true);
    const answer = await askAssistant(question);
    setTyping(false);
    setMessages((prev) => [...prev, { role: "assistant", text: answer }]);
  };

  return (
    <>
      {/* Floating button */}
      {!open && (
        <button
          onClick={onOpen}
          className="group fixed bottom-6 right-6 z-50 flex h-14 w-14 animate-float items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-accent-violet shadow-[0_0_30px_rgba(99,102,241,0.5)] transition-transform hover:scale-110"
        >
          <span className="absolute inset-0 animate-ping rounded-full bg-brand-500/30" />
          <Sparkles className="relative h-6 w-6 text-white transition-transform group-hover:rotate-12" />
          <span className="absolute -top-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-emerald-400 text-[8px] font-bold text-white ring-2 ring-white dark:ring-slate-900">
            AI
          </span>
        </button>
      )}

      {/* Chat panel */}
      {open && (
        <div className="fixed bottom-6 right-6 z-50 flex h-[560px] w-[380px] max-w-[calc(100vw-2rem)] animate-slide-up flex-col overflow-hidden rounded-2xl border border-white/30 shadow-2xl glass dark:border-slate-600/40">
          <div className="relative flex items-center gap-3 bg-gradient-to-r from-brand-600 to-accent-violet p-4">
            <div className="pointer-events-none absolute -right-6 -top-6 h-24 w-24 rounded-full bg-white/10 blur-2xl" />
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-white/20 backdrop-blur">
              <Bot className="h-5 w-5 animate-float text-white" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-white">NEXUS AI Assistant</p>
              <p className="text-xs text-brand-100">Your intelligent workflow assistant</p>
            </div>
            <button
              onClick={onClose}
              className="rounded-lg p-1.5 text-white/80 transition-colors hover:bg-white/10 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto p-4">
            {messages.map((m, i) => (
              <div
                key={i}
                className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed shadow-sm ${
                    m.role === "user"
                      ? "rounded-br-sm bg-gradient-to-r from-brand-500 to-brand-600 text-white"
                      : "rounded-bl-sm bg-white/90 text-slate-700 dark:bg-slate-800/90 dark:text-slate-200"
                  }`}
                >
                  {m.text}
                </div>
              </div>
            ))}
            {typing && (
              <div className="flex justify-start">
                <div className="rounded-2xl rounded-bl-sm bg-white/90 px-3.5 py-2 shadow-sm dark:bg-slate-800/90">
                  <TypingDots />
                </div>
              </div>
            )}
          </div>

          <div className="border-t border-slate-200/60 p-3 dark:border-slate-600/40">
            <div className="mb-2 flex flex-wrap gap-1.5">
              {assistantSuggestions.slice(0, 3).map((q) => (
                <button
                  key={q}
                  onClick={() => send(q)}
                  className="rounded-full border border-brand-200 bg-white/80 px-2.5 py-1 text-[11px] font-medium text-brand-700 transition-all hover:scale-105 hover:bg-brand-50 dark:border-brand-500/40 dark:bg-slate-800/80 dark:text-brand-300"
                >
                  {q}
                </button>
              ))}
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                send(input);
              }}
              className="flex items-center gap-2"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask NEXUS anything..."
                className="min-w-0 flex-1 rounded-xl border border-slate-200 bg-white/90 px-3.5 py-2 text-sm text-slate-700 placeholder-slate-400 outline-none transition-all focus:border-brand-400 focus:shadow-glow dark:border-slate-600 dark:bg-slate-800/90 dark:text-slate-200"
              />
              <button
                type="submit"
                disabled={!input.trim() || typing}
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-r from-brand-500 to-accent-violet text-white shadow-glow transition-transform enabled:hover:scale-110 disabled:opacity-40"
              >
                <Send className="h-4 w-4" />
              </button>
            </form>
            <p className="mt-2 text-center text-[10px] text-slate-400 dark:text-slate-500">
              Simulated responses — LLM integration via FastAPI comes later.
            </p>
          </div>
        </div>
      )}
    </>
  );
}
