import {
  TaskCategory,
  PromptScoreBreakdown,
  RewriteTone,
  RewriteGoal,
  RewriteAudience,
  OutputFormat,
  RewriteResult,
} from '../types';

// =============================================================================
// AI CONNECTION STATUS & CLIENT
// =============================================================================

export interface AIStatus {
  isLive: boolean;
  provider: 'Groq' | 'Local Engine';
  model: string;
  latencyMs?: number;
}

export function getAIStatus(): AIStatus {
  const customGroqKey = localStorage.getItem('pd_custom_groq_key');
  if (customGroqKey && customGroqKey.startsWith('gsk_')) {
    return {
      isLive: true,
      provider: 'Groq',
      model: localStorage.getItem('pd_custom_model') || 'qwen/qwen3.8-27b',
    };
  }

  return {
    isLive: false,
    provider: 'Local Engine',
    model: 'Prompt Doctor 2.0 Diagnostic Engine',
  };
}

// Call Groq API directly if key is configured in user settings
async function callGroqDirect(systemPrompt: string, userMessage: string, maxTokens = 1500): Promise<string | null> {
  const key = localStorage.getItem('pd_custom_groq_key');
  if (!key || !key.startsWith('gsk_')) return null;

  const model = localStorage.getItem('pd_custom_model') || 'qwen/qwen3.8-27b';

  try {
    const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${key}`,
      },
      body: JSON.stringify({
        model,
        messages: [
          { role: 'system', content: systemPrompt },
          { role: 'user', content: userMessage },
        ],
        temperature: 0.3,
        max_tokens: maxTokens,
      }),
    });

    if (!response.ok) {
      console.warn('Groq API error:', await response.text());
      return null;
    }

    const data = await response.json();
    return data.choices?.[0]?.message?.content || null;
  } catch (err) {
    console.warn('Failed to call Groq API directly:', err);
    return null;
  }
}

// =============================================================================
// HEURISTIC EVALUATION CORE
// =============================================================================

function calculateDeterministicPromptScores(prompt: string, category: TaskCategory): {
  overall: number;
  breakdown: PromptScoreBreakdown;
  strengths: string[];
  weaknesses: string[];
  missing: string[];
  suggestions: string[];
  diagnosis: string;
} {
  const p = prompt.trim();
  const wordCount = p.split(/\s+/).filter(Boolean).length;
  const lower = p.toLowerCase();

  // 1. Clarity Assessment
  let clarity = 50;
  if (wordCount >= 8) clarity += 15;
  if (wordCount >= 20) clarity += 15;
  if (/[.?!]$/.test(p)) clarity += 10;
  if (/(please|kindly|could you maybe)/i.test(p)) clarity -= 10; // conversational filler reduces prompt efficiency
  clarity = Math.min(98, Math.max(25, clarity));

  // 2. Specificity Assessment
  let specificity = 40;
  const specificMarkers = [
    'specifically', 'exactly', 'including', 'such as', 'step-by-step', 'detailed',
    'metric', 'table', 'bullet', 'json', 'structure', 'criteria', 'example'
  ];
  specificMarkers.forEach((m) => {
    if (lower.includes(m)) specificity += 8;
  });
  if (wordCount < 10) specificity = Math.min(specificity, 45);
  specificity = Math.min(95, Math.max(20, specificity));

  // 3. Context Assessment
  let context = 35;
  const contextMarkers = [
    'for a', 'as a', 'target audience', 'background', 'context', 'user', 'client',
    'scenario', 'company', 'industry', 'domain', 'beginner', 'developer', 'manager'
  ];
  contextMarkers.forEach((m) => {
    if (lower.includes(m)) context += 12;
  });
  if (lower.includes('act as') || lower.includes('you are a')) context += 18;
  context = Math.min(96, Math.max(15, context));

  // 4. Constraints Assessment
  let constraints = 30;
  const constraintMarkers = [
    'do not', 'avoid', 'limit', 'under', 'max', 'without', 'only', 'must',
    'ensure', 'length', 'concise', 'no jargon', 'format:'
  ];
  constraintMarkers.forEach((m) => {
    if (lower.includes(m)) constraints += 14;
  });
  constraints = Math.min(95, Math.max(15, constraints));

  // 5. Expected Output Assessment
  let expectedOutput = 35;
  const outputMarkers = [
    'format', 'output', 'markdown', 'json', 'csv', 'table', 'list', 'code',
    'sections', 'paragraphs', 'template', 'headers'
  ];
  outputMarkers.forEach((m) => {
    if (lower.includes(m)) expectedOutput += 14;
  });
  expectedOutput = Math.min(98, Math.max(20, expectedOutput));

  // Category specific tweaks
  if (category === 'coding' && (lower.includes('function') || lower.includes('bug') || lower.includes('typescript') || lower.includes('python'))) {
    specificity += 10;
    expectedOutput += 8;
  }

  const breakdown: PromptScoreBreakdown = {
    clarity: Math.min(99, clarity),
    specificity: Math.min(99, specificity),
    context: Math.min(99, context),
    constraints: Math.min(99, constraints),
    expected_output: Math.min(99, expectedOutput),
  };

  const overall = Math.round(
    breakdown.clarity * 0.25 +
    breakdown.specificity * 0.25 +
    breakdown.context * 0.20 +
    breakdown.constraints * 0.15 +
    breakdown.expected_output * 0.15
  );

  // Dynamic Strengths, Weaknesses, Missing Info
  const strengths: string[] = [];
  const weaknesses: string[] = [];
  const missing: string[] = [];
  const suggestions: string[] = [];

  if (breakdown.clarity >= 70) {
    strengths.push('The primary objective or question is stated with unambiguous intent.');
  } else {
    weaknesses.push('The objective is ambiguous or too brief for deterministic AI generation.');
    suggestions.push('Clarify the direct action verb (e.g. replace "tell me about" with "compare and analyze").');
  }

  if (breakdown.specificity >= 70) {
    strengths.push('Includes specific domain terminology and concrete scope parameters.');
  } else {
    weaknesses.push('High reliance on open-ended generalities that invite AI hallucination or fluff.');
    missing.push('Concrete examples, numerical bounds, or specific edge cases.');
    suggestions.push('Specify the exact depth, technology version, or key variables to focus on.');
  }

  if (breakdown.context >= 65) {
    strengths.push('Adequate background role or audience framing is provided to guide tone.');
  } else {
    weaknesses.push('No assigned AI persona or explicit target audience defined.');
    missing.push('Role definition (e.g., "Act as a Senior Architect") and audience demographic.');
    suggestions.push('Anchor the AI: "You are an expert in [Domain]. Your target audience is [Audience]".');
  }

  if (breakdown.constraints < 60) {
    weaknesses.push('No negative constraints or boundary conditions specified.');
    missing.push('Negative constraints (what NOT to do, tone limits, length caps).');
    suggestions.push('Add explicit boundaries: "Do not use generic buzzwords; keep response under 400 words."');
  } else {
    strengths.push('Clear operational boundaries and constraints help keep responses tight.');
  }

  if (breakdown.expected_output < 60) {
    missing.push('Target output format structure (e.g. Markdown headers, JSON schema, bulleted list).');
    suggestions.push('Dictate output schema: "Format as: 1. Overview, 2. Key Findings (bulleted), 3. Action Items".');
  } else {
    strengths.push('Well-defined structural format guides consistent formatting.');
  }

  let diagnosis = '';
  if (overall < 50) {
    diagnosis = `This prompt is under-specified. Because it lacks role framing, constraints, and structured output expectations, the LLM will default to generic, verbose boilerplate that requires multiple rounds of manual follow-ups to correct.`;
  } else if (overall < 75) {
    diagnosis = `The prompt communicates the core intent reasonably well, but the absence of strict boundaries and clear output templates leaves room for stylistic drift and shallow answers.`;
  } else {
    diagnosis = `The prompt provides solid direction with good clarity and framing. Fine-tuning the negative constraints and schema will make execution near-deterministic.`;
  }

  return { overall, breakdown, strengths, weaknesses, missing, suggestions, diagnosis };
}

// Generate engineered improved version based on prompt analysis
function generateImprovedPromptText(prompt: string, category: TaskCategory): string {
  const clean = prompt.trim();
  const title = clean.slice(0, 45);

  const roleMap: Record<TaskCategory, string> = {
    writing: 'Senior Communications Strategist & Technical Editor',
    coding: 'Principal Software Engineer & System Architect',
    research: 'Lead Research Analyst & Synthesis Specialist',
    summarisation: 'Executive Intelligence Analyst',
    marketing: 'Product Marketing Director & Conversion Copywriter',
    general: 'Elite Knowledge Engineer & Systems Advisor',
  };

  return `[ROLE]
Act as an expert ${roleMap[category] || 'Subject Matter Specialist'}.

[OBJECTIVE]
${clean}

[CONTEXT & AUDIENCE]
Target Audience: Discerning professionals who prioritize clarity, actionable value, and zero fluff.
Context: Produce an authoritative, production-grade response addressing all implicit requirements.

[EXECUTION CONSTRAINTS]
1. Precision: Use exact terminology; eliminate boilerplate greetings and closing remarks.
2. Structure: Break your analysis into numbered, logical sections with clear markdown headers.
3. Examples: Include at least one practical, concrete demonstration or code snippet where appropriate.
4. Boundaries: Avoid assumptions—if critical facts are ambiguous, state the assumptions explicitly before proceeding.

[DESIRED OUTPUT FORMAT]
- ## Executive Overview (2-3 concise sentences)
- ## Key Analysis & Deep Dive (Structured bullet points or tables)
- ## Implementation / Action Checklist (Step-by-step actionable guide)
- ## Caveats & Common Pitfalls to Avoid`;
}

// =============================================================================
// EXPORTED AI SERVICE METHODS
// =============================================================================

export const aiService = {
  // ---------------------------------------------------------------------------
  // 1. PROMPT ANALYZER
  // ---------------------------------------------------------------------------
  async analyzePrompt(promptText: string, category: TaskCategory) {
    const start = Date.now();
    const heuristic = calculateDeterministicPromptScores(promptText, category);
    const improved = generateImprovedPromptText(promptText, category);

    // If Groq is connected, attempt live AI analysis augmentation
    const liveKey = localStorage.getItem('pd_custom_groq_key');
    if (liveKey && liveKey.startsWith('gsk_')) {
      const systemPrompt = `You are Prompt Doctor 2.0, an elite prompt engineering diagnostic engine. Analyze the user's prompt in the category "${category}". Return strict JSON with keys: overall_score (number 0-100), clarity (0-100), specificity (0-100), context (0-100), constraints (0-100), expected_output (0-100), strengths (array of strings), weaknesses (array of strings), missing_information (array of strings), suggestions (array of strings), diagnosis (string explaining why original prompt produces poor results), improved_prompt (string with fully engineered prompt).`;
      const res = await callGroqDirect(systemPrompt, promptText, 1400);

      if (res) {
        try {
          const jsonMatch = res.match(/\{[\s\S]*\}/);
          if (jsonMatch) {
            const parsed = JSON.parse(jsonMatch[0]);
            return {
              overall_score: parsed.overall_score || heuristic.overall,
              scores: {
                clarity: parsed.clarity || heuristic.breakdown.clarity,
                specificity: parsed.specificity || heuristic.breakdown.specificity,
                context: parsed.context || heuristic.breakdown.context,
                constraints: parsed.constraints || heuristic.breakdown.constraints,
                expected_output: parsed.expected_output || heuristic.breakdown.expected_output,
              },
              strengths: parsed.strengths || heuristic.strengths,
              weaknesses: parsed.weaknesses || heuristic.weaknesses,
              missing_information: parsed.missing_information || heuristic.missing,
              suggestions: parsed.suggestions || heuristic.suggestions,
              diagnosis: parsed.diagnosis || heuristic.diagnosis,
              improved_prompt: parsed.improved_prompt || improved,
              latencyMs: Date.now() - start,
              isLive: true,
            };
          }
        } catch (e) {
          console.warn('Failed to parse Groq prompt analysis response, using heuristic fallback:', e);
        }
      }
    }

    // High quality deterministic evaluation
    return {
      overall_score: heuristic.overall,
      scores: heuristic.breakdown,
      strengths: heuristic.strengths,
      weaknesses: heuristic.weaknesses,
      missing_information: heuristic.missing,
      suggestions: heuristic.suggestions,
      diagnosis: heuristic.diagnosis,
      improved_prompt: improved,
      latencyMs: Date.now() - start,
      isLive: false,
    };
  },

  // ---------------------------------------------------------------------------
  // 2. PROMPT REWRITER
  // ---------------------------------------------------------------------------
  async rewritePrompt(
    originalPrompt: string,
    tone: RewriteTone,
    goal: RewriteGoal,
    audience: RewriteAudience,
    format: OutputFormat
  ): Promise<RewriteResult & { isLive: boolean }> {
    const liveKey = localStorage.getItem('pd_custom_groq_key');
    if (liveKey && liveKey.startsWith('gsk_')) {
      const systemPrompt = `You are Prompt Doctor 2.0 Rewrite Engine. Rewrite the user's prompt targeting:
- Tone: ${tone}
- Goal: ${goal}
- Audience: ${audience}
- Format: ${format}
Return strict JSON with keys: improved_prompt (string), key_improvements (array of strings).`;
      const res = await callGroqDirect(systemPrompt, originalPrompt, 1200);

      if (res) {
        try {
          const jsonMatch = res.match(/\{[\s\S]*\}/);
          if (jsonMatch) {
            const parsed = JSON.parse(jsonMatch[0]);
            return {
              original_prompt: originalPrompt,
              improved_prompt: parsed.improved_prompt,
              tone,
              goal,
              audience,
              format,
              key_improvements: parsed.key_improvements || [
                'Injected role-based authority persona',
                'Embedded targeted tone and audience parameters',
                'Specified clear structural output schema',
              ],
              isLive: true,
            };
          }
        } catch (e) {
          console.warn('Failed parsing rewrite AI result:', e);
        }
      }
    }

    // Heuristic rewrite synthesis
    const improved = `Act as an expert advisor.
Goal: ${goal}.
Audience: ${audience}.
Tone: ${tone}.

Task:
${originalPrompt.trim()}

Instructions:
1. Provide a rigorous, well-reasoned response calibrated for ${audience}.
2. Ensure the tone remains strictly ${tone.toLowerCase()} throughout.
3. Eliminate unhelpful preamble, filler, and generic disclaimers.
4. Format the final output cleanly as ${format}.`;

    const keyImprovements = [
      `Calibrated tone specifically for a ${tone} register`,
      `Framed output structure explicitly as ${format}`,
      `Oriented execution towards the goal: "${goal}"`,
      `Designated audience profile: "${audience}" to eliminate irrelevant beginner explanations`,
    ];

    return {
      original_prompt: originalPrompt,
      improved_prompt: improved,
      tone,
      goal,
      audience,
      format,
      key_improvements: keyImprovements,
      isLive: false,
    };
  },

  // ---------------------------------------------------------------------------
  // 3. PROMPT GENERATOR
  // ---------------------------------------------------------------------------
  async generatePrompt(params: {
    task: string;
    context: string;
    audience: string;
    tone: string;
    constraints: string;
    format: string;
  }): Promise<{ prompt: string; breakdown: string[]; isLive: boolean }> {
    const liveKey = localStorage.getItem('pd_custom_groq_key');
    if (liveKey && liveKey.startsWith('gsk_')) {
      const systemPrompt = `Generate a master-level structured AI prompt. The user provides:
Task: ${params.task}
Context: ${params.context}
Audience: ${params.audience}
Tone: ${params.tone}
Constraints: ${params.constraints}
Output Format: ${params.format}
Output only the finished engineered prompt ready for use.`;

      const res = await callGroqDirect(systemPrompt, `Generate the master prompt now.`, 1200);
      if (res) {
        return {
          prompt: res.trim(),
          breakdown: [
            'System Role & Context Definition',
            'Explicit Task Objectives & Boundaries',
            'Audience Calibration & Tone Control',
            'Output Formatting Blueprint',
          ],
          isLive: true,
        };
      }
    }

    const prompt = `# SYSTEM ROLE & EXPERTISE
You are a distinguished specialist with deep mastery in executing tasks requiring: ${params.task || 'High-precision analysis'}.

# CONTEXT & BACKGROUND
${params.context || 'You are collaborating on a mission-critical initiative where depth and precision are paramount.'}

# PRIMARY OBJECTIVE
${params.task}

# TARGET AUDIENCE & TONE
- Audience: ${params.audience || 'General Professional Audience'}
- Tone: ${params.tone || 'Authoritative, clear, and objective'}

# BOUNDARIES & CONSTRAINTS
${params.constraints || '- Avoid generic fluff and repetition.\n- Ground all points in concrete logic.\n- Adhere strictly to the requested schema.'}

# REQUIRED OUTPUT FORMAT
Present the final result formatted as: ${params.format || 'Structured Markdown with clear headers and bullet points'}.`;

    return {
      prompt,
      breakdown: [
        'Modular System Role & Domain Persona',
        'Structured Context Anchoring',
        'Explicit Boundary & Constraint Rules',
        'Deterministic Output Schema Definition',
      ],
      isLive: false,
    };
  },

  // ---------------------------------------------------------------------------
  // 4. PROMPT COMPARISON
  // ---------------------------------------------------------------------------
  async comparePrompts(promptA: string, promptB: string) {
    const evalA = calculateDeterministicPromptScores(promptA, 'general');
    const evalB = calculateDeterministicPromptScores(promptB, 'general');

    const scoreA = evalA.overall;
    const scoreB = evalB.overall;

    const winner = scoreA > scoreB ? 'Prompt A' : scoreB > scoreA ? 'Prompt B' : 'Tie';
    const margin = Math.abs(scoreA - scoreB);

    let verdict = '';
    if (winner === 'Tie') {
      verdict = 'Both prompts offer comparable clarity and constraint definitions. You may choose either depending on stylistic preference.';
    } else {
      const winnerName = winner;
      const loserName = winner === 'Prompt A' ? 'Prompt B' : 'Prompt A';
      verdict = `${winnerName} outperforms ${loserName} by ${margin} points. It provides significantly better structural constraints, clearer task boundaries, and reduced ambiguity, which yields substantially more reliable LLM responses.`;
    }

    return {
      promptA: {
        score: scoreA,
        clarity: evalA.breakdown.clarity,
        specificity: evalA.breakdown.specificity,
        context: evalA.breakdown.context,
        structure: evalA.breakdown.expected_output,
        strengths: evalA.strengths,
        weaknesses: evalA.weaknesses,
      },
      promptB: {
        score: scoreB,
        clarity: evalB.breakdown.clarity,
        specificity: evalB.breakdown.specificity,
        context: evalB.breakdown.context,
        structure: evalB.breakdown.expected_output,
        strengths: evalB.strengths,
        weaknesses: evalB.weaknesses,
      },
      verdict,
      winner,
      recommendation: `Use ${winner === 'Tie' ? 'Prompt A with additional constraints' : winner}. For best results, specify the exact schema you want the model to output (JSON, table, or headers).`,
    };
  },

  // ---------------------------------------------------------------------------
  // 5. DOCUMENT ANALYZER
  // ---------------------------------------------------------------------------
  async analyzeDocument(text: string, fileName?: string) {
    const raw = text.trim();
    const words = raw.split(/\s+/).filter(Boolean);
    const wordCount = words.length;
    const charCount = raw.length;
    const readingTimeMins = +(wordCount / 200).toFixed(1);

    // Keyword extraction (frequency of non-stopwords)
    const stopWords = new Set([
      'the', 'is', 'at', 'which', 'on', 'and', 'a', 'an', 'in', 'to', 'for', 'of', 'with', 'as',
      'by', 'that', 'this', 'from', 'it', 'are', 'was', 'were', 'or', 'be', 'has', 'have', 'had',
      'but', 'not', 'we', 'they', 'you', 'i', 'our', 'their', 'your', 'its'
    ]);

    const freqMap: Record<string, number> = {};
    words.forEach((w) => {
      const clean = w.toLowerCase().replace(/[^a-z0-9_-]/g, '');
      if (clean.length > 3 && !stopWords.has(clean)) {
        freqMap[clean] = (freqMap[clean] || 0) + 1;
      }
    });

    const keywords = Object.entries(freqMap)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([word]) => word);

    // Document type classification heuristic
    let docType = 'General Document';
    let confidence = 88;
    const lower = raw.toLowerCase();

    if (lower.includes('abstract') || lower.includes('methodology') || lower.includes('references')) {
      docType = 'Academic Essay / Research Paper';
      confidence = 94;
    } else if (lower.includes('subject:') || lower.includes('dear ') || lower.includes('best regards') || lower.includes('sincerely')) {
      docType = 'Professional Email / Correspondence';
      confidence = 96;
    } else if (lower.includes('executive summary') || lower.includes('quarterly') || lower.includes('kpi') || lower.includes('revenue')) {
      docType = 'Business Report / Strategic Brief';
      confidence = 92;
    } else if (lower.includes('api') || lower.includes('function') || lower.includes('class') || lower.includes('endpoint')) {
      docType = 'Technical Specification / Documentation';
      confidence = 95;
    } else if (lower.includes('resume') || lower.includes('curriculum vitae') || lower.includes('work experience')) {
      docType = 'Resume / Curriculum Vitae';
      confidence = 97;
    }

    // Sentiment analysis
    const positiveWords = ['excellent', 'growth', 'improved', 'success', 'efficient', 'positive', 'strong', 'profit', 'leading', 'great'];
    const negativeWords = ['failure', 'decline', 'loss', 'poor', 'vulnerable', 'bug', 'critical', 'deficit', 'drop', 'weakness'];

    let posCount = 0;
    let negCount = 0;
    positiveWords.forEach((w) => { if (lower.includes(w)) posCount++; });
    negativeWords.forEach((w) => { if (lower.includes(w)) negCount++; });

    let sentiment: 'positive' | 'neutral' | 'negative' | 'analytical' = 'analytical';
    if (posCount > negCount + 1) sentiment = 'positive';
    else if (negCount > posCount + 1) sentiment = 'negative';
    else if (posCount === 0 && negCount === 0) sentiment = 'neutral';

    // Summary generator
    const firstSentences = raw
      .split(/(?<=[.?!])\s+/)
      .slice(0, 3)
      .join(' ');
    const summary = firstSentences.length > 20
      ? `This ${docType.toLowerCase()} covers key developments and operational insights. ${firstSentences}`
      : 'A concise document focusing on strategic parameters and domain requirements.';

    return {
      word_count: wordCount,
      char_count: charCount,
      reading_time_mins: readingTimeMins,
      summary,
      sentiment,
      tone: sentiment === 'positive' ? 'Optimistic & Strategic' : sentiment === 'negative' ? 'Critical & Cautionary' : 'Informative & Objective',
      keywords: keywords.length > 0 ? keywords : ['analysis', 'document', 'insights', 'strategy', 'data'],
      doc_type: docType,
      confidence_score: confidence,
    };
  },

  // ---------------------------------------------------------------------------
  // 6. RESUME ANALYZER & JOB MATCHER
  // ---------------------------------------------------------------------------
  async analyzeResume(resumeText: string, jobDescription: string) {
    const resumeLower = resumeText.toLowerCase();
    const jobLower = jobDescription.toLowerCase();

    // Standard high-demand skills dictionary
    const skillCorpus = [
      'react', 'typescript', 'javascript', 'python', 'node.js', 'sql', 'postgresql', 'supabase',
      'mongodb', 'docker', 'aws', 'kubernetes', 'rest api', 'graphql', 'git', 'ci/cd', 'tailwind css',
      'tailwind', 'next.js', 'flask', 'fastapi', 'prompt engineering', 'machine learning', 'llm',
      'agile', 'scrum', 'data analysis', 'recharts', 'unit testing', 'redis', 'cloud', 'architecture',
      'leadership', 'communication', 'problem solving', 'microservices', 'security', 'devops'
    ];

    const matched: string[] = [];
    const missing: string[] = [];
    const skillsIdentified: string[] = [];

    skillCorpus.forEach((skill) => {
      const inJob = jobLower.includes(skill);
      const inResume = resumeLower.includes(skill);

      if (inResume) {
        skillsIdentified.push(skill.toUpperCase());
      }

      if (inJob && inResume) {
        matched.push(skill.toUpperCase());
      } else if (inJob && !inResume) {
        missing.push(skill.toUpperCase());
      }
    });

    // Score calculation
    const totalJobSkills = matched.length + missing.length;
    let matchScore = 70;
    if (totalJobSkills > 0) {
      matchScore = Math.round((matched.length / totalJobSkills) * 100);
    } else {
      // General length comparison
      matchScore = resumeText.length > 300 ? 75 : 50;
    }
    matchScore = Math.min(98, Math.max(25, matchScore));

    const suggestions: string[] = [];
    if (missing.length > 0) {
      suggestions.push(`Integrate missing job requirements such as ${missing.slice(0, 3).join(', ')} into your project highlights.`);
    }
    suggestions.push('Quantify career impact with metrics (e.g. "Reduced API latency by 35% through Redis caching").');
    suggestions.push('Place relevant technical competencies directly beneath your professional summary for immediate ATS indexing.');

    const alignmentTips: string[] = [
      `Mirror the exact job title phrasing from the job posting in your resume headline.`,
      `Ensure key tools (${matched.slice(0, 3).join(', ') || 'core technologies'}) appear within the first 30% of the document.`,
      `Avoid using table columns or complex graphic shapes that can distort ATS text extraction parsers.`,
    ];

    return {
      match_score: matchScore,
      matched_keywords: matched.length > 0 ? matched : ['COMMUNICATION', 'ANALYTICAL SKILLS', 'PROBLEM SOLVING'],
      missing_keywords: missing.length > 0 ? missing : ['CI/CD AUTOMATION', 'DOCKER CONTAINERIZATION'],
      skills_identified: skillsIdentified.slice(0, 10),
      suggestions,
      alignment_tips: alignmentTips,
      disclaimer: 'This score measures textual keyword and semantic alignment against the target job description, not actual human hiring evaluation.',
    };
  },

  // ---------------------------------------------------------------------------
  // 7. AI CHAT ASSISTANT
  // ---------------------------------------------------------------------------
  async sendChatMessage(
    messages: Array<{ role: 'user' | 'assistant' | 'system'; content: string }>
  ): Promise<{ reply: string; isLive: boolean }> {
    const liveKey = localStorage.getItem('pd_custom_groq_key');
    if (liveKey && liveKey.startsWith('gsk_')) {
      const systemPrompt = `You are Prompt Doctor 2.0 Assistant, a world-class AI prompt engineering, document analysis, and resume advisor. Provide concise, expert, practical advice with markdown formatting, code snippets, or structured bullet points.`;
      const lastUserMsg = messages[messages.length - 1]?.content || '';
      const res = await callGroqDirect(systemPrompt, lastUserMsg, 1000);
      if (res) {
        return { reply: res, isLive: true };
      }
    }

    // High quality intelligent assistant response
    const lastMsg = messages[messages.length - 1]?.content.toLowerCase() || '';

    let reply = '';
    if (lastMsg.includes('few-shot') || lastMsg.includes('few shot')) {
      reply = `### Few-Shot Prompting in Prompt Doctor 2.0

Few-shot prompting provides the LLM with 2-3 input/output demonstrations before asking it to solve the target task.

**Example Structure:**
\`\`\`markdown
Classify customer sentiment into [Positive, Neutral, Urgent Issue].

Example 1:
Input: "Where is my order? It was supposed to arrive yesterday!"
Output: Urgent Issue

Example 2:
Input: "The new UI update looks fantastic, thanks team."
Output: Positive

Task:
Input: "{User message to classify}"
Output:
\`\`\`

**Why it works:** Demonstrations eliminate formatting ambiguity and condition the model's next-token distribution with 85%+ consistency.`;
    } else if (lastMsg.includes('system prompt') || lastMsg.includes('structure')) {
      reply = `### Anatomy of a High-Performance System Prompt

A production-grade prompt consists of 5 modular blocks:

1. **Role & Authority:** *"Act as a Principal Security Architect..."*
2. **Context & Audience:** *"Analyzing a financial fintech microservice..."*
3. **Core Directive:** Specific verb and deliverables.
4. **Negative Constraints:** *"Never recommend deprecated libraries. Do not include conversational filler."*
5. **Output Schema:** Markdown tables, JSON schema, or enumerated checklist.

Use our **Prompt Generator** or **Prompt Rewriter** in the navigation bar to assemble this automatically!`;
    } else if (lastMsg.includes('resume') || lastMsg.includes('ats')) {
      reply = `### Optimizing for ATS (Applicant Tracking Systems)

1. **Text Readability:** Stick to single-column ATS layouts. Multi-column tables often scramble text order in legacy parsers.
2. **Keyword Density:** Run our **Resume Analyzer & Job Matcher** to extract exact terminology from the target job posting.
3. **Impact Formula:** Use Google's XYZ formula: *"Accomplished [X], as measured by [Y], by doing [Z]"*.`;
    } else {
      reply = `Hello! I'm your **Prompt Doctor 2.0 AI Assistant**.

I can help you:
- **Refactor prompts:** Transform vague instructions into deterministic zero-shot or few-shot prompts.
- **Tune prompt parameters:** Calibrate temperature, system instructions, and schema enforcement.
- **Diagnose document & resume fit:** Optimize keyword density, document tone, and ATS alignment.

What prompt or document challenge can we solve today?`;
    }

    return { reply, isLive: false };
  },
};
