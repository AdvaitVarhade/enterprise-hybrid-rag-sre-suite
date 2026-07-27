"use client";

import { useState, useRef, useEffect } from "react";
import { Send, Bot, User, FileText, Loader2, Zap, UploadCloud, CheckCircle, X, FileUp } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface DocumentResponse {
  content: string;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  context?: DocumentResponse[];
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState(false);
  const [showUploader, setShowUploader] = useState(false);
  const [sessionId, setSessionId] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setSessionId(`session_${Math.random().toString(36).substring(2, 9)}_${Date.now()}`);
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMsg: Message = { id: Date.now().toString(), role: "user", content: input };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsLoading(true);

    try {
      const res = await fetch("http://127.0.0.1:8000/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: userMsg.content, session_id: sessionId }),
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => null);
        throw new Error(errorData?.detail || `Server error: ${res.status}`);
      }

      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { id: (Date.now() + 1).toString(), role: "assistant", content: data.answer, context: data.context },
      ]);
    } catch (error: any) {
      setMessages((prev) => [
        ...prev,
        { id: (Date.now() + 1).toString(), role: "assistant", content: `🚨 Error: ${error.message || "Failed to fetch."}` },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    setUploadSuccess(false);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("http://127.0.0.1:8000/upload", { method: "POST", body: formData });
      if (!res.ok) {
        const err = await res.json().catch(() => null);
        throw new Error(err?.detail || `Upload failed: ${res.status}`);
      }
      setUploadSuccess(true);
      setTimeout(() => { setShowUploader(false); setUploadSuccess(false); }, 2000);
    } catch (error: any) {
      alert(`Upload error: ${error.message}`);
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  return (
    <div className="app-shell">

      {/* ── Header ── */}
      <header className="app-header">
        <div style={{ display: "flex", alignItems: "center", gap: "14px" }}>
          <div style={{
            width: 40, height: 40, borderRadius: 12, flexShrink: 0,
            background: "linear-gradient(135deg, #6366f1, #8b5cf6, #38bdf8)",
            display: "flex", alignItems: "center", justifyContent: "center",
            boxShadow: "0 4px 20px rgba(56,189,248,0.25)"
          }}>
            <Bot size={20} color="white" />
          </div>
          <div>
            <h1 style={{
              fontSize: 18, fontWeight: 700, lineHeight: 1.1,
              background: "linear-gradient(90deg, #fff, #bae6fd)",
              WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent"
            }}>Agency Agents</h1>
            <p style={{ fontSize: 11, color: "rgba(125,211,252,0.8)", display: "flex", alignItems: "center", gap: 4, marginTop: 3 }}>
              <Zap size={11} color="#38bdf8" /> Enterprise Hybrid RAG
            </p>
          </div>
        </div>

        <button
          onClick={() => setShowUploader(!showUploader)}
          style={{
            display: "flex", alignItems: "center", gap: 8,
            padding: "8px 16px", borderRadius: 10, fontSize: 14, fontWeight: 500,
            background: "rgba(255,255,255,0.05)", border: "1px solid rgba(255,255,255,0.1)",
            color: "white", cursor: "pointer", transition: "background 0.2s"
          }}
          onMouseEnter={e => (e.currentTarget.style.background = "rgba(255,255,255,0.1)")}
          onMouseLeave={e => (e.currentTarget.style.background = "rgba(255,255,255,0.05)")}
        >
          <FileUp size={15} color="#38bdf8" />
          Upload Data
        </button>
      </header>

      {/* ── Upload Drawer (slides under header) ── */}
      <AnimatePresence>
        {showUploader && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.2 }}
            style={{
              position: "absolute", top: 69, left: 0, right: 0, zIndex: 25,
              background: "rgba(18,18,22,0.97)", backdropFilter: "blur(20px)",
              borderBottom: "1px solid rgba(255,255,255,0.08)",
              padding: "20px 24px", boxShadow: "0 8px 32px rgba(0,0,0,0.4)"
            }}
          >
            <div style={{ maxWidth: 720, margin: "0 auto" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                <h3 style={{ fontSize: 15, fontWeight: 600, color: "white", display: "flex", alignItems: "center", gap: 8 }}>
                  <UploadCloud size={18} color="#38bdf8" /> Upload Custom Documents
                </h3>
                <button onClick={() => setShowUploader(false)} style={{ background: "none", border: "none", color: "#6b7280", cursor: "pointer" }}>
                  <X size={18} />
                </button>
              </div>
              <div style={{ position: "relative", border: "2px dashed rgba(255,255,255,0.15)", borderRadius: 16, padding: "36px 24px", display: "flex", flexDirection: "column", alignItems: "center", gap: 10, background: "rgba(255,255,255,0.03)", cursor: "pointer" }}>
                <input
                  type="file" ref={fileInputRef} onChange={handleFileUpload}
                  accept=".pdf,.txt,.md" disabled={isUploading}
                  style={{ position: "absolute", inset: 0, opacity: 0, cursor: "pointer", width: "100%", height: "100%" }}
                />
                {isUploading ? (
                  <><Loader2 size={28} color="#38bdf8" className="animate-spin" /><p style={{ color: "#bae6fd", fontSize: 14 }}>Ingesting & hot-reloading RAG chain...</p></>
                ) : uploadSuccess ? (
                  <><CheckCircle size={28} color="#34d399" /><p style={{ color: "#6ee7b7", fontSize: 14 }}>Upload complete! Ready to query.</p></>
                ) : (
                  <><UploadCloud size={28} color="#38bdf8" /><p style={{ color: "#d1d5db", fontSize: 14 }}>Click or drag PDF / TXT / MD files here</p><p style={{ color: "#6b7280", fontSize: 12 }}>Files are instantly embedded and indexed.</p></>
                )}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Message Feed ── */}
      <div className="app-feed">
        <div style={{ maxWidth: 720, margin: "0 auto", display: "flex", flexDirection: "column", gap: 28 }}>

          {messages.length === 0 && (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 16, marginTop: 80, color: "#6b7280" }}>
              <div style={{ width: 72, height: 72, borderRadius: "50%", background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.08)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                <Bot size={36} color="rgba(56,189,248,0.4)" />
              </div>
              <div style={{ textAlign: "center" }}>
                <h2 style={{ fontSize: 20, fontWeight: 600, color: "#e5e7eb", marginBottom: 6 }}>How can I help you today?</h2>
                <p style={{ fontSize: 14 }}>Ask about internal protocols or upload your own files to query them.</p>
              </div>
            </div>
          )}

          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25 }}
              style={{ display: "flex", gap: 14, flexDirection: msg.role === "user" ? "row-reverse" : "row" }}
            >
              {/* Avatar */}
              <div style={{
                width: 32, height: 32, borderRadius: "50%", flexShrink: 0,
                display: "flex", alignItems: "center", justifyContent: "center",
                background: msg.role === "user"
                  ? "rgba(255,255,255,0.08)"
                  : "linear-gradient(135deg,#6366f1,#38bdf8)",
                border: "1px solid rgba(255,255,255,0.12)"
              }}>
                {msg.role === "user" ? <User size={15} color="#e5e7eb" /> : <Bot size={15} color="white" />}
              </div>

              {/* Bubble */}
              <div style={{ display: "flex", flexDirection: "column", alignItems: msg.role === "user" ? "flex-end" : "flex-start", maxWidth: "82%" }}>
                <div style={{
                  padding: "12px 18px", borderRadius: 20, fontSize: 15, lineHeight: 1.65,
                  borderTopRightRadius: msg.role === "user" ? 4 : 20,
                  borderTopLeftRadius: msg.role === "user" ? 20 : 4,
                  background: msg.role === "user" ? "rgba(255,255,255,0.09)" : "transparent",
                  border: msg.role === "user" ? "1px solid rgba(255,255,255,0.1)" : "none",
                  color: "#e5e7eb",
                  whiteSpace: "pre-wrap",
                }}>
                  {msg.content}
                </div>

                {/* Sources */}
                {msg.context && msg.context.length > 0 && (
                  <motion.div
                    initial={{ opacity: 0, height: 0, y: -4 }}
                    animate={{ opacity: 1, height: "auto", y: 0 }}
                    transition={{ duration: 0.35, ease: "easeOut" }}
                    style={{ marginTop: 10, width: "100%", paddingLeft: 8, borderLeft: "2px solid rgba(99,102,241,0.35)", overflow: "hidden" }}
                  >
                    <p style={{ fontSize: 10, fontWeight: 700, color: "rgba(129,140,248,0.75)", textTransform: "uppercase", letterSpacing: "0.09em", display: "flex", alignItems: "center", gap: 4, marginBottom: 8 }}>
                      <FileText size={10} /> Sources Retrieved
                    </p>
                    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                      {msg.context.map((doc, i) => (
                        <motion.div
                          key={i}
                          initial={{ opacity: 0, x: -8 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ duration: 0.25, delay: i * 0.07 }}
                          style={{ background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.07)", borderRadius: 10, padding: "8px 12px", fontSize: 12, color: "#9ca3af", lineHeight: 1.5, cursor: "default" }}
                          onMouseEnter={e => { (e.currentTarget as HTMLElement).style.background = "rgba(255,255,255,0.08)"; (e.currentTarget as HTMLElement).style.color = "#d1d5db"; }}
                          onMouseLeave={e => { (e.currentTarget as HTMLElement).style.background = "rgba(255,255,255,0.04)"; (e.currentTarget as HTMLElement).style.color = "#9ca3af"; }}
                        >
                          {doc.content.length > 220 ? doc.content.slice(0, 220) + "…" : doc.content}
                        </motion.div>
                      ))}
                    </div>
                  </motion.div>
                )}
              </div>
            </motion.div>
          ))}

          {isLoading && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} style={{ display: "flex", gap: 14, alignItems: "center" }}>
              <div style={{ width: 32, height: 32, borderRadius: "50%", flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "center", background: "linear-gradient(135deg,#6366f1,#38bdf8)" }}>
                <Bot size={15} color="white" />
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8, color: "rgba(125,211,252,0.8)", fontSize: 15 }}>
                <Loader2 size={16} color="#38bdf8" className="animate-spin" />
                Synthesizing response…
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* ── Input Bar ── */}
      <div className="app-input-bar">
        <div style={{ maxWidth: 720, margin: "0 auto" }}>
          <form onSubmit={handleSubmit} style={{ position: "relative", display: "flex", alignItems: "center" }}>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Message Agency Agents…"
              disabled={isLoading}
              style={{
                width: "100%", padding: "14px 56px 14px 18px", borderRadius: 16, fontSize: 15,
                background: "#18181b", border: "1px solid rgba(255,255,255,0.1)",
                color: "white", outline: "none", transition: "border-color 0.2s",
              }}
              onFocus={e => (e.currentTarget.style.borderColor = "rgba(56,189,248,0.5)")}
              onBlur={e => (e.currentTarget.style.borderColor = "rgba(255,255,255,0.1)")}
            />
            <button
              type="submit"
              disabled={!input.trim() || isLoading}
              style={{
                position: "absolute", right: 8,
                width: 36, height: 36, borderRadius: 10,
                background: input.trim() && !isLoading ? "white" : "rgba(255,255,255,0.1)",
                border: "none", cursor: input.trim() && !isLoading ? "pointer" : "not-allowed",
                display: "flex", alignItems: "center", justifyContent: "center",
                transition: "background 0.2s", flexShrink: 0
              }}
            >
              <Send size={16} color={input.trim() && !isLoading ? "#09090b" : "#6b7280"} />
            </button>
          </form>
          <p style={{ textAlign: "center", fontSize: 11, color: "#4b5563", marginTop: 8 }}>
            Agency Agents can make mistakes. Verify critical information.
          </p>
        </div>
      </div>

    </div>
  );
}
