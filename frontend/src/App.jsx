import { useEffect, useRef, useState } from "react";
import {
  Brain, Database, FileText, FolderOpen, MessageSquare, Plus,
  Send, Settings, Trash2, Upload, User, Bot, Activity, PanelLeftClose
} from "lucide-react";

const API = "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Request failed");
  return data;
}

export default function App() {
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Hello! I'm ZAVERO, your personal AI assistant. Upload a document or ask me a question." }
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [health, setHealth] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [memories, setMemories] = useState([]);
  const [tab, setTab] = useState("chat");
  const [notice, setNotice] = useState("");
  const [showSidebar, setShowSidebar] = useState(true);
  const [memoryText, setMemoryText] = useState("");
  const fileRef = useRef(null);
  const bottomRef = useRef(null);

  async function refresh() {
    try {
      const [h, d, m] = await Promise.all([
        request("/health"), request("/documents"), request("/memories")
      ]);
      setHealth(h); setDocuments(d.documents || []); setMemories(m.memories || []);
    } catch (error) {
      setHealth({ status: "offline", detail: error.message });
    }
  }

  useEffect(() => { refresh(); }, []);
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  async function sendMessage(event) {
    event?.preventDefault();
    const message = input.trim();
    if (!message || busy) return;
    setInput("");
    setMessages(old => [...old, { role: "user", content: message }]);
    setBusy(true);
    try {
      const result = await request("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message })
      });
      setMessages(old => [...old, {
        role: "assistant", content: result.answer,
        sources: result.sources || [], steps: result.steps || [], route: result.route
      }]);
    } catch (error) {
      setMessages(old => [...old, { role: "assistant", content: `Error: ${error.message}` }]);
    } finally {
      setBusy(false);
    }
  }

  async function uploadFile(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    setNotice(`Uploading ${file.name}...`);
    try {
      const result = await request("/documents/upload", { method: "POST", body: form });
      setNotice(`${result.filename}: indexed ${result.chunks_added} chunks.`);
      await refresh();
    } catch (error) { setNotice(error.message); }
    event.target.value = "";
  }

  async function addMemory(event) {
    event.preventDefault();
    if (!memoryText.trim()) return;
    try {
      await request("/memories", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: memoryText })
      });
      setMemoryText("");
      setNotice("Memory saved.");
      await refresh();
    } catch (error) { setNotice(error.message); }
  }

  async function removeMemory(id) {
    if (!window.confirm("Delete this saved memory?")) return;
    try { await request(`/memories/${id}`, { method: "DELETE" }); await refresh(); }
    catch (error) { setNotice(error.message); }
  }

  async function removeDocument(filename) {
    if (!window.confirm(`Delete ${filename} and its indexed chunks?`)) return;
    try { await request(`/documents/${encodeURIComponent(filename)}`, { method: "DELETE" }); await refresh(); }
    catch (error) { setNotice(error.message); }
  }

  return (
    <div className="app-shell">
      {showSidebar && <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Brain size={21}/></div><div><b>ZAVERO</b><small>LOCAL INTELLIGENCE</small></div></div>
        <button className={`nav-item ${tab === "chat" ? "active" : ""}`} onClick={() => setTab("chat")}><MessageSquare size={18}/> Chat</button>
        <button className={`nav-item ${tab === "documents" ? "active" : ""}`} onClick={() => setTab("documents")}><FolderOpen size={18}/> Knowledge files <span>{documents.length}</span></button>
        <button className={`nav-item ${tab === "memory" ? "active" : ""}`} onClick={() => setTab("memory")}><Database size={18}/> Memory <span>{memories.length}</span></button>
        <div className="sidebar-bottom">
          <div className="connection"><span className={`status-dot ${health?.ollama === "connected" ? "online" : ""}`}></span><div><b>{health?.ollama === "connected" ? "Ollama connected" : "Ollama unavailable"}</b><small>{health?.chat_model || "Checking local model..."}</small></div></div>
          <button className="nav-item" onClick={() => refresh()}><Activity size={18}/> Refresh status</button>
        </div>
      </aside>}

      <main className="main">
        <header className="topbar">
          <div className="top-left">
            <button className="icon-btn" onClick={() => setShowSidebar(!showSidebar)} title="Toggle sidebar"><PanelLeftClose size={18}/></button>
            <div><div className="eyebrow">ZAVERO WORKSPACE</div><h1>{tab === "chat" ? "Assistant" : tab === "documents" ? "Knowledge library" : "Personal memory"}</h1></div>
          </div>
          <div className="local-pill"><span className="status-dot online"></span> Local environment</div>
        </header>

        {notice && <div className="notice" onClick={() => setNotice("")}>{notice} <span>×</span></div>}

        {tab === "chat" && <section className="chat-layout">
          <div className="chat-scroll">
            {messages.length === 1 && <div className="welcome">
              <div className="welcome-icon"><Brain size={28}/></div>
              <div className="eyebrow">YOUR PRIVATE KNOWLEDGE SPACE</div>
              <h2>Think with your own<br/><em>knowledge base.</em></h2>
              <p>Ask questions about your files, retrieve saved memories, or explore an idea with your local AI.</p>
              <div className="suggestions">
                {["List my uploaded documents", "What can you help me with?", "Search my knowledge base"].map(q => <button key={q} onClick={() => setInput(q)}>{q} <span>↗</span></button>)}
              </div>
            </div>}
            {messages.map((m, i) => <article className={`message ${m.role}`} key={i}>
              <div className="avatar">{m.role === "assistant" ? <Bot size={18}/> : <User size={18}/>}</div>
              <div className="message-body">
                <div className="message-name">{m.role === "assistant" ? "ZAVERO" : "YOU"}</div>
                <div className="message-text">{m.content}</div>
                {m.sources?.length > 0 && <div className="source-box"><b><FileText size={14}/> Retrieved sources</b>{m.sources.map((s, j) => <div className="source" key={j}><span>{s.filename}</span><small>Chunk {Number(s.chunk) + 1}</small><p>{s.text.slice(0, 220)}{s.text.length > 220 ? "..." : ""}</p></div>)}</div>}
                {m.steps?.length > 0 && <details className="steps"><summary>Agent activity · {m.steps.length} steps</summary>{m.steps.map((s, j) => <div key={j}>↳ {s}</div>)}</details>}
              </div>
            </article>)}
            {busy && <div className="thinking"><span></span><span></span><span></span> Agent is thinking...</div>}
            <div ref={bottomRef}/>
          </div>
          <form className="composer" onSubmit={sendMessage}>
            <button type="button" className="attach-btn" title="Upload a document" onClick={() => fileRef.current?.click()}><Upload size={19}/></button>
            <input ref={fileRef} type="file" accept=".pdf,.docx,.txt,.md" hidden onChange={uploadFile}/>
            <input value={input} onChange={e => setInput(e.target.value)} placeholder="Ask your personal knowledge assistant..." disabled={busy}/>
            <button className="send-btn" disabled={!input.trim() || busy}><Send size={18}/></button>
          </form>
          <div className="composer-foot">Local model · Your documents stay on this computer · Verify important answers</div>
        </section>}

        {tab === "documents" && <section className="content-page">
          <div className="page-intro"><div><h2>Your knowledge library</h2><p>Upload documents to make them searchable by your assistant.</p></div><button className="primary-btn" onClick={() => fileRef.current?.click()}><Plus size={17}/> Add file</button><input ref={fileRef} type="file" hidden accept=".pdf,.docx,.txt,.md" onChange={uploadFile}/></div>
          <div className="file-list">{documents.length === 0 ? <div className="empty"><FolderOpen size={30}/><b>No documents yet</b><p>Upload a PDF, DOCX, TXT or Markdown file.</p></div> : documents.map(doc => <div className="file-row" key={doc.filename}><div className="file-icon"><FileText/></div><div className="file-info"><b>{doc.filename}</b><small>{doc.chunks} indexed chunks</small></div><button className="icon-btn danger" onClick={() => removeDocument(doc.filename)} title="Delete document"><Trash2 size={17}/></button></div>)}</div>
        </section>}

        {tab === "memory" && <section className="content-page">
          <div className="page-intro"><div><h2>Personal memory</h2><p>Save facts and preferences that should be available to future conversations.</p></div></div>
          <form className="memory-form" onSubmit={addMemory}><textarea value={memoryText} onChange={e => setMemoryText(e.target.value)} placeholder="Example: I prefer explanations in simple Hinglish, step by step..." rows={3}/><button className="primary-btn" disabled={!memoryText.trim()}><Plus size={17}/> Save memory</button></form>
          <div className="memory-list">{memories.length === 0 ? <div className="empty"><Brain size={30}/><b>No saved memories</b><p>Add a preference or useful fact above.</p></div> : memories.map(m => <div className="memory-row" key={m.id}><div className="memory-bullet"><Brain size={16}/></div><p>{m.content}</p><button className="icon-btn danger" onClick={() => removeMemory(m.id)}><Trash2 size={17}/></button></div>)}</div>
        </section>}
      </main>
    </div>
  );
}
