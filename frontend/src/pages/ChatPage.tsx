import React, { useState, useEffect, useRef } from 'react';
import {
  MessageSquare,
  Send,
  Plus,
  Copy,
  Check,
  Bot,
  User,
  Sparkles,
  Trash2,
  RefreshCw,
} from 'lucide-react';
import { ChatConversation, ChatMessage } from '../types';
import { aiService } from '../services/aiService';
import { dbService } from '../services/db';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/Toast';

export default function ChatPage() {
  const { user } = useAuth();
  const { toast, success, error } = useToast();

  const [conversations, setConversations] = useState<ChatConversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputText, setInputText] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const starterQuestions = [
    'How do I structure a few-shot prompt for deterministic JSON output?',
    'Explain the 5 pillars of the Prompt Doctor clinical scoring methodology.',
    'How should I optimize my software engineer resume for modern ATS parsers?',
    'What are the best negative constraints to prevent LLM hallucinations?',
  ];

  // Load conversations
  useEffect(() => {
    if (!user) return;
    const loadConvs = async () => {
      const convList = await dbService.getChatConversations(user.id);
      setConversations(convList);

      if (convList.length > 0) {
        setActiveConvId(convList[0].id);
      } else {
        // Create initial conversation
        const initial = await dbService.createChatConversation(user.id, 'Prompt Engineering Assistant');
        setConversations([initial]);
        setActiveConvId(initial.id);
      }
    };
    loadConvs();
  }, [user]);

  // Load messages when activeConvId changes
  useEffect(() => {
    if (!activeConvId) return;
    const loadMsgs = async () => {
      const msgs = await dbService.getChatMessages(activeConvId);
      if (msgs.length === 0) {
        // Add welcome message
        const welcome: Omit<ChatMessage, 'id' | 'created_at'> = {
          conversation_id: activeConvId,
          user_id: user?.id || 'anon',
          sender: 'assistant',
          message:
            'Hello! I am your **Prompt Doctor 2.0 AI Assistant**.\n\nAsk me anything about refining prompt architecture, structuring few-shot demonstrations, diagnosing document sentiments, or tuning ATS keyword coverage.',
        };
        const saved = await dbService.saveChatMessage(welcome);
        setMessages([saved]);
      } else {
        setMessages(msgs);
      }
    };
    loadMsgs();
  }, [activeConvId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isSending]);

  const handleNewChat = async () => {
    if (!user) return;
    const newConv = await dbService.createChatConversation(user.id, `New Chat ${conversations.length + 1}`);
    setConversations([newConv, ...conversations]);
    setActiveConvId(newConv.id);
  };

  const handleSend = async (textToSend?: string) => {
    const text = (textToSend || inputText).trim();
    if (!text || !activeConvId || !user || isSending) return;

    setInputText('');

    // Save user message
    const userMsg = await dbService.saveChatMessage({
      conversation_id: activeConvId,
      user_id: user.id,
      sender: 'user',
      message: text,
    });

    const updatedMessages = [...messages, userMsg];
    setMessages(updatedMessages);
    setIsSending(true);

    try {
      const chatPayload = updatedMessages.map((m) => ({
        role: m.sender as 'user' | 'assistant' | 'system',
        content: m.message,
      }));

      const res = await aiService.sendChatMessage(chatPayload);

      const botMsg = await dbService.saveChatMessage({
        conversation_id: activeConvId,
        user_id: user.id,
        sender: 'assistant',
        message: res.reply,
      });

      setMessages((prev) => [...prev, botMsg]);
    } catch (err: any) {
      error(err.message || 'Failed to receive AI response');
    } finally {
      setIsSending(false);
    }
  };

  const handleCopyMessage = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    toast('Response copied to clipboard', 'success');
    setTimeout(() => setCopiedId(null), 2000);
  };

  return (
    <div className="h-[calc(100vh-8.5rem)] flex flex-col md:flex-row gap-4 max-w-6xl mx-auto">
      {/* Left Conversations Sidebar */}
      <div className="w-full md:w-64 shrink-0 flex flex-col justify-between p-4 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
        <div className="space-y-4">
          <button
            type="button"
            onClick={handleNewChat}
            className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-purple-600 hover:bg-purple-700 text-white text-xs font-semibold shadow-xs transition-all"
          >
            <Plus className="w-4 h-4" />
            <span>New Chat</span>
          </button>

          <div className="space-y-1 overflow-y-auto max-h-[60vh]">
            <span className="px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
              Saved Conversations
            </span>
            {conversations.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => setActiveConvId(c.id)}
                className={`w-full text-left px-3 py-2.5 rounded-xl text-xs font-medium truncate transition-colors flex items-center gap-2 ${
                  activeConvId === c.id
                    ? 'bg-purple-50 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 font-semibold'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                <MessageSquare className="w-3.5 h-3.5 shrink-0" />
                <span className="truncate">{c.title}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400">
          History saved to your isolated database.
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs overflow-hidden">
        {/* Messages Scroll Area */}
        <div className="flex-1 p-4 sm:p-6 overflow-y-auto space-y-4">
          {messages.map((m) => {
            const isUser = m.sender === 'user';
            return (
              <div
                key={m.id}
                className={`flex gap-3 max-w-3xl ${isUser ? 'ml-auto flex-row-reverse' : ''}`}
              >
                <div
                  className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 text-white ${
                    isUser
                      ? 'bg-indigo-600'
                      : 'bg-gradient-to-tr from-purple-600 to-indigo-600 shadow-md shadow-purple-500/20'
                  }`}
                >
                  {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                </div>

                <div
                  className={`relative group p-4 rounded-2xl text-xs md:text-sm leading-relaxed ${
                    isUser
                      ? 'bg-purple-600 text-white rounded-tr-xs'
                      : 'bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 rounded-tl-xs'
                  }`}
                >
                  <div className="whitespace-pre-wrap font-sans">{m.message}</div>

                  {!isUser && (
                    <button
                      type="button"
                      onClick={() => handleCopyMessage(m.id, m.message)}
                      className="absolute bottom-2 right-2 p-1.5 rounded-lg opacity-0 group-hover:opacity-100 hover:bg-slate-200 dark:hover:bg-slate-800 transition-all text-slate-500"
                      title="Copy response"
                    >
                      {copiedId === m.id ? (
                        <Check className="w-3.5 h-3.5 text-emerald-600" />
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                    </button>
                  )}
                </div>
              </div>
            );
          })}

          {isSending && (
            <div className="flex gap-3 max-w-3xl">
              <div className="w-8 h-8 rounded-xl bg-purple-600 text-white flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4" />
              </div>
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 flex items-center gap-2 text-xs text-slate-400">
                <RefreshCw className="w-3.5 h-3.5 animate-spin text-purple-600" />
                <span>Prompt Doctor is reasoning...</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Starter chips if conversation is brief */}
        {messages.length <= 2 && (
          <div className="px-4 pb-2 flex flex-wrap gap-1.5">
            {starterQuestions.map((q, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => handleSend(q)}
                className="text-[11px] px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-purple-500 dark:hover:border-purple-500 bg-slate-50 dark:bg-slate-950 text-slate-700 dark:text-slate-300 text-left transition-colors"
              >
                {q}
              </button>
            ))}
          </div>
        )}

        {/* Input Bar */}
        <div className="p-4 border-t border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-950/50">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex items-center gap-2"
          >
            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Ask about prompt tuning, few-shot structures, or document insights..."
              className="flex-1 p-3 rounded-2xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs md:text-sm focus:ring-2 focus:ring-purple-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={isSending || !inputText.trim()}
              className="p-3 rounded-2xl bg-purple-600 hover:bg-purple-700 text-white shadow-xs transition-all disabled:opacity-40"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
