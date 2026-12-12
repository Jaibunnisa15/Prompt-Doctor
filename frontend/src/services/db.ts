import { getSupabase, isSupabaseConfigured } from '../lib/supabase';
import {
  PromptAnalysisRecord,
  DocumentAnalysisRecord,
  ResumeAnalysisRecord,
  SavedPrompt,
  ChatConversation,
  ChatMessage,
  UserProfile,
  DashboardStats,
} from '../types';

// =============================================================================
// LOCAL DATABASE STORAGE HELPERS (FALLBACK & DEMO MODE)
// =============================================================================

const STORAGE_KEYS = {
  PROFILES: 'pd_db_profiles',
  PROMPTS: 'pd_db_prompt_analyses',
  DOCUMENTS: 'pd_db_doc_analyses',
  RESUMES: 'pd_db_resume_analyses',
  SAVED_PROMPTS: 'pd_db_saved_prompts',
  CONVERSATIONS: 'pd_db_conversations',
  MESSAGES: 'pd_db_messages',
};

function getLocalTable<T>(key: string): T[] {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function setLocalTable<T>(key: string, data: T[]): void {
  try {
    localStorage.setItem(key, JSON.stringify(data));
  } catch (err) {
    console.error('Failed to write to local storage:', err);
  }
}

// Generate random UUID-like string
export function generateId(): string {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return 'pd_' + Math.random().toString(36).substring(2, 11) + Date.now().toString(36);
}

// =============================================================================
// DATABASE SERVICE METHODS
// =============================================================================

export const dbService = {
  // ---------------------------------------------------------------------------
  // USER PROFILES
  // ---------------------------------------------------------------------------
  async getUserProfile(userId: string): Promise<UserProfile | null> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('profiles')
          .select('*')
          .eq('id', userId)
          .single();
        if (!error && data) return data as UserProfile;
      }
    }

    const profiles = getLocalTable<UserProfile>(STORAGE_KEYS.PROFILES);
    return profiles.find((p) => p.id === userId) || null;
  },

  async updateUserProfile(userId: string, updates: Partial<UserProfile>): Promise<UserProfile> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('profiles')
          .update({ ...updates, updated_at: new Date().toISOString() })
          .eq('id', userId)
          .select()
          .single();
        if (!error && data) return data as UserProfile;
      }
    }

    const profiles = getLocalTable<UserProfile>(STORAGE_KEYS.PROFILES);
    const index = profiles.findIndex((p) => p.id === userId);
    let updated: UserProfile;

    if (index >= 0) {
      updated = { ...profiles[index], ...updates, updated_at: new Date().toISOString() };
      profiles[index] = updated;
    } else {
      updated = {
        id: userId,
        email: updates.email || 'user@example.com',
        full_name: updates.full_name || 'Prompt Engineer',
        role: updates.role || 'user',
        created_at: new Date().toISOString(),
        ...updates,
      };
      profiles.push(updated);
    }

    setLocalTable(STORAGE_KEYS.PROFILES, profiles);
    return updated;
  },

  // ---------------------------------------------------------------------------
  // PROMPT ANALYSES
  // ---------------------------------------------------------------------------
  async getPromptAnalyses(userId: string): Promise<PromptAnalysisRecord[]> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('prompt_analyses')
          .select('*')
          .eq('user_id', userId)
          .order('created_at', { ascending: false });
        if (!error && data) {
          return data.map((d) => ({
            ...d,
            scores: d.scores_json || d.scores,
          })) as PromptAnalysisRecord[];
        }
      }
    }

    const all = getLocalTable<PromptAnalysisRecord>(STORAGE_KEYS.PROMPTS);
    return all.filter((r) => r.user_id === userId).sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
  },

  async savePromptAnalysis(record: Omit<PromptAnalysisRecord, 'id' | 'created_at'>): Promise<PromptAnalysisRecord> {
    const newRecord: PromptAnalysisRecord = {
      ...record,
      id: generateId(),
      created_at: new Date().toISOString(),
    };

    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('prompt_analyses')
          .insert({
            user_id: newRecord.user_id,
            title: newRecord.title,
            prompt_text: newRecord.prompt_text,
            task_category: newRecord.task_category,
            overall_score: newRecord.overall_score,
            scores_json: newRecord.scores,
            strengths: newRecord.strengths,
            weaknesses: newRecord.weaknesses,
            missing_information: newRecord.missing_information,
            suggestions: newRecord.suggestions,
            diagnosis: newRecord.diagnosis,
            improved_prompt: newRecord.improved_prompt,
          })
          .select()
          .single();

        if (!error && data) {
          return {
            ...data,
            scores: data.scores_json,
          } as PromptAnalysisRecord;
        }
      }
    }

    const all = getLocalTable<PromptAnalysisRecord>(STORAGE_KEYS.PROMPTS);
    all.unshift(newRecord);
    setLocalTable(STORAGE_KEYS.PROMPTS, all);
    return newRecord;
  },

  async deletePromptAnalysis(id: string, userId: string): Promise<boolean> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        await client.from('prompt_analyses').delete().eq('id', id).eq('user_id', userId);
        return true;
      }
    }

    const all = getLocalTable<PromptAnalysisRecord>(STORAGE_KEYS.PROMPTS);
    const filtered = all.filter((r) => r.id !== id || r.user_id !== userId);
    setLocalTable(STORAGE_KEYS.PROMPTS, filtered);
    return true;
  },

  // ---------------------------------------------------------------------------
  // DOCUMENT ANALYSES
  // ---------------------------------------------------------------------------
  async getDocumentAnalyses(userId: string): Promise<DocumentAnalysisRecord[]> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('document_analyses')
          .select('*')
          .eq('user_id', userId)
          .order('created_at', { ascending: false });
        if (!error && data) return data as DocumentAnalysisRecord[];
      }
    }

    const all = getLocalTable<DocumentAnalysisRecord>(STORAGE_KEYS.DOCUMENTS);
    return all.filter((r) => r.user_id === userId).sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
  },

  async saveDocumentAnalysis(record: Omit<DocumentAnalysisRecord, 'id' | 'created_at'>): Promise<DocumentAnalysisRecord> {
    const newRecord: DocumentAnalysisRecord = {
      ...record,
      id: generateId(),
      created_at: new Date().toISOString(),
    };

    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('document_analyses')
          .insert({
            user_id: newRecord.user_id,
            title: newRecord.title,
            file_name: newRecord.file_name,
            file_type: newRecord.file_type,
            input_text: newRecord.input_text,
            word_count: newRecord.word_count,
            char_count: newRecord.char_count,
            reading_time_mins: newRecord.reading_time_mins,
            summary: newRecord.summary,
            sentiment: newRecord.sentiment,
            tone: newRecord.tone,
            keywords: newRecord.keywords,
            doc_type: newRecord.doc_type,
            confidence_score: newRecord.confidence_score,
          })
          .select()
          .single();
        if (!error && data) return data as DocumentAnalysisRecord;
      }
    }

    const all = getLocalTable<DocumentAnalysisRecord>(STORAGE_KEYS.DOCUMENTS);
    all.unshift(newRecord);
    setLocalTable(STORAGE_KEYS.DOCUMENTS, all);
    return newRecord;
  },

  async deleteDocumentAnalysis(id: string, userId: string): Promise<boolean> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        await client.from('document_analyses').delete().eq('id', id).eq('user_id', userId);
        return true;
      }
    }

    const all = getLocalTable<DocumentAnalysisRecord>(STORAGE_KEYS.DOCUMENTS);
    setLocalTable(STORAGE_KEYS.DOCUMENTS, all.filter((r) => r.id !== id || r.user_id !== userId));
    return true;
  },

  // ---------------------------------------------------------------------------
  // RESUME ANALYSES
  // ---------------------------------------------------------------------------
  async getResumeAnalyses(userId: string): Promise<ResumeAnalysisRecord[]> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('resume_analyses')
          .select('*')
          .eq('user_id', userId)
          .order('created_at', { ascending: false });
        if (!error && data) return data as ResumeAnalysisRecord[];
      }
    }

    const all = getLocalTable<ResumeAnalysisRecord>(STORAGE_KEYS.RESUMES);
    return all.filter((r) => r.user_id === userId).sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
  },

  async saveResumeAnalysis(record: Omit<ResumeAnalysisRecord, 'id' | 'created_at'>): Promise<ResumeAnalysisRecord> {
    const newRecord: ResumeAnalysisRecord = {
      ...record,
      id: generateId(),
      created_at: new Date().toISOString(),
    };

    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('resume_analyses')
          .insert({
            user_id: newRecord.user_id,
            title: newRecord.title,
            resume_text: newRecord.resume_text,
            job_description: newRecord.job_description,
            match_score: newRecord.match_score,
            matched_keywords: newRecord.matched_keywords,
            missing_keywords: newRecord.missing_keywords,
            skills_identified: newRecord.skills_identified,
            suggestions: newRecord.suggestions,
            alignment_tips: newRecord.alignment_tips,
            disclaimer: newRecord.disclaimer,
          })
          .select()
          .single();
        if (!error && data) return data as ResumeAnalysisRecord;
      }
    }

    const all = getLocalTable<ResumeAnalysisRecord>(STORAGE_KEYS.RESUMES);
    all.unshift(newRecord);
    setLocalTable(STORAGE_KEYS.RESUMES, all);
    return newRecord;
  },

  async deleteResumeAnalysis(id: string, userId: string): Promise<boolean> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        await client.from('resume_analyses').delete().eq('id', id).eq('user_id', userId);
        return true;
      }
    }

    const all = getLocalTable<ResumeAnalysisRecord>(STORAGE_KEYS.RESUMES);
    setLocalTable(STORAGE_KEYS.RESUMES, all.filter((r) => r.id !== id || r.user_id !== userId));
    return true;
  },

  // ---------------------------------------------------------------------------
  // SAVED PROMPTS
  // ---------------------------------------------------------------------------
  async getSavedPrompts(userId: string): Promise<SavedPrompt[]> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('saved_prompts')
          .select('*')
          .eq('user_id', userId)
          .order('created_at', { ascending: false });
        if (!error && data) return data as SavedPrompt[];
      }
    }

    const all = getLocalTable<SavedPrompt>(STORAGE_KEYS.SAVED_PROMPTS);
    return all.filter((p) => p.user_id === userId);
  },

  async savePrompt(prompt: Omit<SavedPrompt, 'id' | 'created_at'>): Promise<SavedPrompt> {
    const newPrompt: SavedPrompt = {
      ...prompt,
      id: generateId(),
      created_at: new Date().toISOString(),
    };

    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('saved_prompts')
          .insert(newPrompt)
          .select()
          .single();
        if (!error && data) return data as SavedPrompt;
      }
    }

    const all = getLocalTable<SavedPrompt>(STORAGE_KEYS.SAVED_PROMPTS);
    all.unshift(newPrompt);
    setLocalTable(STORAGE_KEYS.SAVED_PROMPTS, all);
    return newPrompt;
  },

  async deleteSavedPrompt(id: string, userId: string): Promise<boolean> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        await client.from('saved_prompts').delete().eq('id', id).eq('user_id', userId);
        return true;
      }
    }

    const all = getLocalTable<SavedPrompt>(STORAGE_KEYS.SAVED_PROMPTS);
    setLocalTable(STORAGE_KEYS.SAVED_PROMPTS, all.filter((p) => p.id !== id || p.user_id !== userId));
    return true;
  },

  // ---------------------------------------------------------------------------
  // CHAT CONVERSATIONS & MESSAGES
  // ---------------------------------------------------------------------------
  async getChatConversations(userId: string): Promise<ChatConversation[]> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('chat_conversations')
          .select('*')
          .eq('user_id', userId)
          .order('updated_at', { ascending: false });
        if (!error && data) return data as ChatConversation[];
      }
    }

    const all = getLocalTable<ChatConversation>(STORAGE_KEYS.CONVERSATIONS);
    return all.filter((c) => c.user_id === userId).sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime());
  },

  async createChatConversation(userId: string, title: string = 'Prompt Engineering Chat'): Promise<ChatConversation> {
    const newConv: ChatConversation = {
      id: generateId(),
      user_id: userId,
      title,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };

    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('chat_conversations')
          .insert(newConv)
          .select()
          .single();
        if (!error && data) return data as ChatConversation;
      }
    }

    const all = getLocalTable<ChatConversation>(STORAGE_KEYS.CONVERSATIONS);
    all.unshift(newConv);
    setLocalTable(STORAGE_KEYS.CONVERSATIONS, all);
    return newConv;
  },

  async getChatMessages(conversationId: string): Promise<ChatMessage[]> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('chat_messages')
          .select('*')
          .eq('conversation_id', conversationId)
          .order('created_at', { ascending: true });
        if (!error && data) return data as ChatMessage[];
      }
    }

    const all = getLocalTable<ChatMessage>(STORAGE_KEYS.MESSAGES);
    return all.filter((m) => m.conversation_id === conversationId);
  },

  async saveChatMessage(msg: Omit<ChatMessage, 'id' | 'created_at'>): Promise<ChatMessage> {
    const newMsg: ChatMessage = {
      ...msg,
      id: generateId(),
      created_at: new Date().toISOString(),
    };

    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client
          .from('chat_messages')
          .insert(newMsg)
          .select()
          .single();

        // update conversation updated_at
        await client
          .from('chat_conversations')
          .update({ updated_at: new Date().toISOString() })
          .eq('id', msg.conversation_id);

        if (!error && data) return data as ChatMessage;
      }
    }

    const all = getLocalTable<ChatMessage>(STORAGE_KEYS.MESSAGES);
    all.push(newMsg);
    setLocalTable(STORAGE_KEYS.MESSAGES, all);

    const convs = getLocalTable<ChatConversation>(STORAGE_KEYS.CONVERSATIONS);
    const cIdx = convs.findIndex((c) => c.id === msg.conversation_id);
    if (cIdx >= 0) {
      convs[cIdx].updated_at = new Date().toISOString();
      setLocalTable(STORAGE_KEYS.CONVERSATIONS, convs);
    }

    return newMsg;
  },

  // ---------------------------------------------------------------------------
  // DASHBOARD STATS & RECENT ACTIVITIES
  // ---------------------------------------------------------------------------
  async getDashboardStats(userId: string): Promise<DashboardStats> {
    const prompts = await this.getPromptAnalyses(userId);
    const documents = await this.getDocumentAnalyses(userId);
    const resumes = await this.getResumeAnalyses(userId);

    const avgPromptScore = prompts.length > 0
      ? Math.round(prompts.reduce((sum, p) => sum + p.overall_score, 0) / prompts.length)
      : 0;

    return {
      totalAnalyses: prompts.length + documents.length + resumes.length,
      documentsAnalyzed: documents.length,
      promptsImproved: prompts.length,
      resumeAnalyses: resumes.length,
      averagePromptScore: avgPromptScore,
    };
  },

  async getRecentActivities(userId: string, limit: number = 8) {
    const prompts = (await this.getPromptAnalyses(userId)).map((p) => ({
      id: p.id,
      title: p.title || 'Prompt Quality Assessment',
      type: 'Prompt Analysis',
      category: p.task_category,
      score: p.overall_score,
      date: p.created_at,
      snippet: p.prompt_text.slice(0, 100) + (p.prompt_text.length > 100 ? '...' : ''),
      path: '/analyzer',
    }));

    const docs = (await this.getDocumentAnalyses(userId)).map((d) => ({
      id: d.id,
      title: d.title || d.file_name || 'Document Intelligence Report',
      type: 'Document Analysis',
      category: d.doc_type,
      score: d.confidence_score,
      date: d.created_at,
      snippet: d.summary ? d.summary.slice(0, 100) + '...' : d.input_text.slice(0, 100),
      path: '/analyzer',
    }));

    const resumes = (await this.getResumeAnalyses(userId)).map((r) => ({
      id: r.id,
      title: r.title || 'Resume & Job Fit Match',
      type: 'Resume Match',
      category: 'Career Alignment',
      score: r.match_score,
      date: r.created_at,
      snippet: `Keyword alignment: ${r.match_score}% · ${r.matched_keywords.length} matched keywords`,
      path: '/resume-analyzer',
    }));

    const combined = [...prompts, ...docs, ...resumes];
    combined.sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime());
    return combined.slice(0, limit);
  },

  // ---------------------------------------------------------------------------
  // ADMIN PANEL STATISTICS & USER MANAGEMENT
  // ---------------------------------------------------------------------------
  async getAllUsersForAdmin(): Promise<UserProfile[]> {
    if (isSupabaseConfigured()) {
      const client = getSupabase();
      if (client) {
        const { data, error } = await client.from('profiles').select('*').order('created_at', { ascending: false });
        if (!error && data && data.length > 0) return data as UserProfile[];
      }
    }

    const profiles = getLocalTable<UserProfile>(STORAGE_KEYS.PROFILES);
    if (profiles.length === 0) {
      // Default sample users for administrative review
      return [
        {
          id: 'admin-001',
          email: 'admin@promptpro.ai',
          full_name: 'Dr. Sarah Connor (Admin)',
          role: 'admin',
          created_at: new Date(Date.now() - 30 * 86400000).toISOString(),
        },
        {
          id: 'pro-002',
          email: 'alex.rivera@techcorp.io',
          full_name: 'Alex Rivera',
          role: 'pro',
          created_at: new Date(Date.now() - 14 * 86400000).toISOString(),
        },
        {
          id: 'user-003',
          email: 'priya.sharma@startup.co',
          full_name: 'Priya Sharma',
          role: 'user',
          created_at: new Date(Date.now() - 4 * 86400000).toISOString(),
        },
      ];
    }
    return profiles;
  },

  // ---------------------------------------------------------------------------
  // SEED SAMPLE DATA (FOR NEW USERS OR DEMO EXPLORATION)
  // ---------------------------------------------------------------------------
  async seedSampleDataIfEmpty(userId: string): Promise<void> {
    const existing = await this.getPromptAnalyses(userId);
    if (existing.length > 0) return;

    // Seed a sample prompt analysis
    await this.savePromptAnalysis({
      user_id: userId,
      title: 'Customer Onboarding Email Prompt',
      prompt_text: 'Write an email welcoming new users to our SaaS analytics platform and encouraging them to complete setup.',
      task_category: 'marketing',
      overall_score: 82,
      scores: {
        clarity: 88,
        specificity: 78,
        context: 80,
        constraints: 75,
        expected_output: 89,
      },
      strengths: [
        'Clear communicative objective (welcome email for SaaS)',
        'Direct identification of the target persona (new users)',
        'Clear action item specified (complete setup)',
      ],
      weaknesses: [
        'Missing length constraints or tone specification',
        'Lacks details on key features to highlight in the setup flow',
      ],
      missing_information: [
        'Product name and unique selling proposition',
        'Specific next step link or CTA text',
        'Tone preference (e.g. enthusiastic, concise, conversational)',
      ],
      suggestions: [
        'Add a persona definition for the AI: "Act as a Senior SaaS Lifecycle Copywriter"',
        'Include a concrete structure: Subject line, Warm greeting, Value reinforcement, 3 setup steps, Clear CTA button copy',
      ],
      diagnosis: 'The prompt establishes the basic goal but lacks structural guidelines and brand tone constraints, leading the LLM to output generic boilerplate.',
      improved_prompt: `Act as a Senior SaaS Lifecycle Marketing Specialist. Write an engaging onboarding welcome email for "Prompt Doctor Pro", an AI prompt engineering platform.

Audience: New developers and business professionals who just signed up.
Goal: Welcome them, build excitement, and guide them to run their first prompt analysis within 3 minutes.
Tone: Conversational, professional, and encouraging.
Format:
- 3 compelling Subject Line alternatives (under 50 characters)
- Email Body with preview text, personal greeting, and 3 bulleted quick-start steps
- Prominent Call to Action button: [Diagnose Your First Prompt]
- Short P.S. offering 24/7 support resources.`,
    });

    // Seed a sample document analysis
    await this.saveDocumentAnalysis({
      user_id: userId,
      title: 'Q3 Product Strategy Executive Summary',
      file_name: 'q3_product_strategy.pdf',
      file_type: 'application/pdf',
      input_text: 'Prompt Doctor Pro Q3 Roadmap: Expanding semantic prompt evaluation, automated doc classification, and high-precision ATS matching. Projected active user growth of 34% through enterprise integrations.',
      word_count: 540,
      char_count: 3620,
      reading_time_mins: 2.7,
      summary: 'Executive brief detailing the Q3 product expansion strategy for Prompt Doctor Pro, highlighting advancements in semantic prompt diagnostic tooling and enterprise scalability.',
      sentiment: 'positive',
      tone: 'Strategic & Analytical',
      keywords: ['semantic evaluation', 'ATS matching', 'prompt intelligence', 'enterprise scalability', 'roadmap'],
      doc_type: 'Executive Brief / Strategy',
      confidence_score: 94,
    });

    // Seed a sample resume analysis
    await this.saveResumeAnalysis({
      user_id: userId,
      title: 'Senior Prompt & Full-Stack Engineer Match',
      resume_text: 'Experienced Full Stack AI Engineer with 5+ years building React, TypeScript, Python Flask, and LLM applications. Proficient in prompt optimization, RAG architectures, and PostgreSQL database performance.',
      job_description: 'Looking for a Senior AI Application Engineer proficient in React, TypeScript, Supabase/PostgreSQL, prompt engineering, and LLM APIs. Experience with ATS algorithms, Tailwind CSS, and Recharts is a major plus.',
      match_score: 88,
      matched_keywords: ['React', 'TypeScript', 'Prompt Engineering', 'LLM', 'PostgreSQL', 'Python'],
      missing_keywords: ['Supabase', 'Tailwind CSS', 'Recharts'],
      skills_identified: ['Full-Stack Development', 'Prompt Architecture', 'RAG Pipelines', 'TypeScript', 'PostgreSQL'],
      suggestions: [
        'Explicitly mention familiarity with Supabase RLS policies in the technical skills section',
        'Highlight any frontend charting libraries (Recharts / D3) used in your recent projects',
      ],
      alignment_tips: [
        'Move prompt optimization experience directly to the top summary bullet',
        'Quantify LLM application results (e.g., latency reduction or accuracy metrics)',
      ],
      disclaimer: 'This score measures textual keyword and semantic alignment against the target job description, not actual hiring probability.',
    });
  },
};
