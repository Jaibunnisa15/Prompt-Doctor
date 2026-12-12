import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileEdit,
  Printer,
  Download,
  Plus,
  Trash2,
  Sparkles,
  ArrowRight,
  Briefcase,
  GraduationCap,
  Award,
  Layers,
  User,
} from 'lucide-react';
import { ResumeData } from '../types';
import { useToast } from '../components/Toast';

export default function ResumeBuilderPage() {
  const { toast, success } = useToast();
  const navigate = useNavigate();

  const [resume, setResume] = useState<ResumeData>({
    personalInfo: {
      fullName: 'Alex Chen',
      jobTitle: 'Senior Full Stack & AI Applications Engineer',
      email: 'alex.chen@promptpro.ai',
      phone: '+1 (555) 382-9912',
      location: 'San Francisco, CA',
      website: 'https://alexchen.dev',
      linkedin: 'linkedin.com/in/alexchen',
      github: 'github.com/alexchen',
    },
    summary:
      'High-impact Software Engineer with 6+ years designing scalable full-stack web applications, LLM orchestration pipelines, and relational database architectures. Proven track record reducing inference token costs by 40% and optimizing end-to-end latency.',
    education: [
      {
        id: 'edu-1',
        degree: 'B.S. in Computer Science',
        institution: 'University of California, Berkeley',
        year: '2019',
        details: 'GPA 3.85 / 4.0 · Dean’s Honor List · Focus on Distributed Systems and Machine Learning',
      },
    ],
    experience: [
      {
        id: 'exp-1',
        role: 'Senior AI Application Engineer',
        company: 'PromptScale Systems',
        duration: '2022 - Present',
        location: 'San Francisco, CA',
        highlights: [
          'Architected multi-tenant prompt optimization engine using React, TypeScript, and Python Flask.',
          'Integrated Groq and OpenAI streaming inference endpoints with sub-350ms median response time.',
          'Designed PostgreSQL database schema with strict Row Level Security (RLS) policies.',
        ],
      },
      {
        id: 'exp-2',
        role: 'Full Stack Software Engineer',
        company: 'CloudMatrix Technologies',
        duration: '2019 - 2022',
        location: 'Mountain View, CA',
        highlights: [
          'Engineered real-time dashboard analytics with React and Recharts serving 120,000 monthly active users.',
          'Built microservices in Python with automated CI/CD deployment pipelines on Docker and Kubernetes.',
        ],
      },
    ],
    skills: {
      languages: ['TypeScript', 'JavaScript', 'Python', 'SQL', 'HTML5/CSS3'],
      frameworks: ['React', 'Next.js', 'Flask', 'Node.js', 'Tailwind CSS'],
      tools: ['Supabase', 'PostgreSQL', 'Docker', 'Git', 'Groq API', 'Recharts'],
      softSkills: ['System Design', 'Technical Leadership', 'Cross-Functional Collaboration'],
    },
    projects: [
      {
        id: 'proj-1',
        title: 'Prompt Doctor 2.0 Platform',
        tech: 'React, TypeScript, Supabase, Groq API',
        link: 'https://promptdoctor.io',
        description: 'Comprehensive AI prompt diagnostic suite with 5-pillar scoring and ATS resume matching.',
      },
      {
        id: 'proj-2',
        title: 'VectorRAG Semantic Search Engine',
        tech: 'Python, FastAPI, PostgreSQL pgvector',
        link: 'https://github.com/alexchen/rag-engine',
        description: 'High-throughput document retrieval pipeline supporting PDF and DOCX contextual embeddings.',
      },
    ],
    certifications: [
      'AWS Certified Solutions Architect – Associate (2023)',
      'DeepLearning.AI Prompt Engineering for Developers Specialization',
    ],
    achievements: [
      '1st Place Winner – Global Generative AI Hackathon (2024)',
      'Published author on high-efficiency prompt optimization in ACM Queue',
    ],
  });

  const [activeTab, setActiveTab] = useState<'edit' | 'preview'>('edit');

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadText = () => {
    const lines = [
      resume.personalInfo.fullName.toUpperCase(),
      resume.personalInfo.jobTitle,
      `${resume.personalInfo.email} | ${resume.personalInfo.phone} | ${resume.personalInfo.location}`,
      `${resume.personalInfo.linkedin} | ${resume.personalInfo.github}`,
      '',
      'PROFESSIONAL SUMMARY',
      '--------------------',
      resume.summary,
      '',
      'TECHNICAL SKILLS',
      '----------------',
      `Languages: ${resume.skills.languages.join(', ')}`,
      `Frameworks: ${resume.skills.frameworks.join(', ')}`,
      `Tools: ${resume.skills.tools.join(', ')}`,
      '',
      'EXPERIENCE',
      '----------',
      ...resume.experience.map(
        (e) => `${e.role} - ${e.company} (${e.duration})\n` + e.highlights.map((h) => `• ${h}`).join('\n')
      ),
      '',
      'EDUCATION',
      '---------',
      ...resume.education.map((ed) => `${ed.degree} - ${ed.institution} (${ed.year})\n${ed.details}`),
    ];

    const blob = new Blob([lines.join('\n')], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${resume.personalInfo.fullName.replace(/\s+/g, '_')}_Resume.txt`;
    a.click();
    URL.revokeObjectURL(url);
    success('ATS plain text resume downloaded');
  };

  const handleSendToMatcher = () => {
    const plainResume = `${resume.personalInfo.fullName}\n${resume.personalInfo.jobTitle}\n\nSummary:\n${resume.summary}\n\nSkills:\n${resume.skills.languages.join(', ')}, ${resume.skills.frameworks.join(', ')}, ${resume.skills.tools.join(', ')}\n\nExperience:\n${resume.experience.map((e) => `${e.role} at ${e.company}:\n` + e.highlights.join('\n')).join('\n\n')}`;
    navigate('/resume-analyzer', { state: { prefillResume: plainResume } });
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div className="no-print">
        <div className="flex items-center gap-2 mb-1.5">
          <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
            <FileEdit className="w-5 h-5" />
          </div>
          <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
            ATS-Friendly Document Generator
          </span>
        </div>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
              Resume Builder
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
              Create a clean, single-column ATS-optimized resume. Live preview, instant PDF export, and seamless integration with the Resume Matcher.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handlePrint}
              className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-semibold text-xs shadow-xs transition-all flex items-center gap-1.5"
            >
              <Printer className="w-4 h-4" />
              <span>Export PDF / Print</span>
            </button>
            <button
              type="button"
              onClick={handleDownloadText}
              className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold flex items-center gap-1.5 transition-colors"
            >
              <Download className="w-4 h-4" />
              <span>TXT</span>
            </button>
            <button
              type="button"
              onClick={handleSendToMatcher}
              className="px-3.5 py-2 rounded-xl bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold flex items-center gap-1.5 shadow-xs transition-colors"
              title="Test this resume in the Resume Analyzer"
            >
              <Briefcase className="w-4 h-4" />
              <span>Test in Matcher</span>
            </button>
          </div>
        </div>
      </div>

      {/* Editor / Preview Tabs */}
      <div className="no-print flex rounded-xl p-1 bg-slate-100 dark:bg-slate-800/80 w-fit">
        <button
          type="button"
          onClick={() => setActiveTab('edit')}
          className={`px-4 py-1.5 text-xs font-bold rounded-lg transition-all ${
            activeTab === 'edit'
              ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-white shadow-xs'
              : 'text-slate-500 dark:text-slate-400'
          }`}
        >
          Editor View
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('preview')}
          className={`px-4 py-1.5 text-xs font-bold rounded-lg transition-all ${
            activeTab === 'preview'
              ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-white shadow-xs'
              : 'text-slate-500 dark:text-slate-400'
          }`}
        >
          ATS Preview View
        </button>
      </div>

      {/* EDIT MODE */}
      {activeTab === 'edit' && (
        <div className="no-print space-y-6">
          {/* Section 1: Personal Information */}
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
              <User className="w-4 h-4 text-purple-500" />
              1. Personal Information
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Full Name</label>
                <input
                  type="text"
                  value={resume.personalInfo.fullName}
                  onChange={(e) =>
                    setResume({ ...resume, personalInfo: { ...resume.personalInfo, fullName: e.target.value } })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Target Job Title</label>
                <input
                  type="text"
                  value={resume.personalInfo.jobTitle}
                  onChange={(e) =>
                    setResume({ ...resume, personalInfo: { ...resume.personalInfo, jobTitle: e.target.value } })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Email</label>
                <input
                  type="email"
                  value={resume.personalInfo.email}
                  onChange={(e) =>
                    setResume({ ...resume, personalInfo: { ...resume.personalInfo, email: e.target.value } })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Phone</label>
                <input
                  type="text"
                  value={resume.personalInfo.phone}
                  onChange={(e) =>
                    setResume({ ...resume, personalInfo: { ...resume.personalInfo, phone: e.target.value } })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Location</label>
                <input
                  type="text"
                  value={resume.personalInfo.location}
                  onChange={(e) =>
                    setResume({ ...resume, personalInfo: { ...resume.personalInfo, location: e.target.value } })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">LinkedIn / Portfolio</label>
                <input
                  type="text"
                  value={resume.personalInfo.linkedin}
                  onChange={(e) =>
                    setResume({ ...resume, personalInfo: { ...resume.personalInfo, linkedin: e.target.value } })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold text-slate-900 dark:text-white"
                />
              </div>
            </div>
          </div>

          {/* Section 2: Professional Summary */}
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-900 dark:text-white">
              2. Professional Summary
            </h3>
            <textarea
              rows={3}
              value={resume.summary}
              onChange={(e) => setResume({ ...resume, summary: e.target.value })}
              className="w-full p-3.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs leading-relaxed"
            />
          </div>

          {/* Section 3: Technical Skills */}
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
              <Layers className="w-4 h-4 text-indigo-500" />
              3. Technical Skills
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Languages (comma-separated)</label>
                <input
                  type="text"
                  value={resume.skills.languages.join(', ')}
                  onChange={(e) =>
                    setResume({
                      ...resume,
                      skills: { ...resume.skills, languages: e.target.value.split(',').map((s) => s.trim()) },
                    })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Frameworks & Libraries</label>
                <input
                  type="text"
                  value={resume.skills.frameworks.join(', ')}
                  onChange={(e) =>
                    setResume({
                      ...resume,
                      skills: { ...resume.skills, frameworks: e.target.value.split(',').map((s) => s.trim()) },
                    })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Tools & Cloud</label>
                <input
                  type="text"
                  value={resume.skills.tools.join(', ')}
                  onChange={(e) =>
                    setResume({
                      ...resume,
                      skills: { ...resume.skills, tools: e.target.value.split(',').map((s) => s.trim()) },
                    })
                  }
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-semibold"
                />
              </div>
            </div>
          </div>

          {/* Section 4: Work Experience */}
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
                <Briefcase className="w-4 h-4 text-emerald-500" />
                4. Work Experience
              </h3>
            </div>
            {resume.experience.map((exp, idx) => (
              <div key={exp.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <input
                    type="text"
                    value={exp.role}
                    placeholder="Role"
                    onChange={(e) => {
                      const updated = [...resume.experience];
                      updated[idx].role = e.target.value;
                      setResume({ ...resume, experience: updated });
                    }}
                    className="p-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold"
                  />
                  <input
                    type="text"
                    value={exp.company}
                    placeholder="Company"
                    onChange={(e) => {
                      const updated = [...resume.experience];
                      updated[idx].company = e.target.value;
                      setResume({ ...resume, experience: updated });
                    }}
                    className="p-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-semibold"
                  />
                  <input
                    type="text"
                    value={exp.duration}
                    placeholder="Duration (e.g. 2022 - Present)"
                    onChange={(e) => {
                      const updated = [...resume.experience];
                      updated[idx].duration = e.target.value;
                      setResume({ ...resume, experience: updated });
                    }}
                    className="p-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-medium"
                  />
                </div>
                <textarea
                  rows={3}
                  value={exp.highlights.join('\n')}
                  placeholder="Bullet points (one per line)"
                  onChange={(e) => {
                    const updated = [...resume.experience];
                    updated[idx].highlights = e.target.value.split('\n');
                    setResume({ ...resume, experience: updated });
                  }}
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-sans"
                />
              </div>
            ))}
          </div>

          {/* Section 5: Education & Certifications */}
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
              <GraduationCap className="w-4 h-4 text-blue-500" />
              5. Education & Achievements
            </h3>
            {resume.education.map((edu, idx) => (
              <div key={edu.id} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="text"
                  value={edu.degree}
                  onChange={(e) => {
                    const updated = [...resume.education];
                    updated[idx].degree = e.target.value;
                    setResume({ ...resume, education: updated });
                  }}
                  className="p-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold"
                />
                <input
                  type="text"
                  value={edu.institution}
                  onChange={(e) => {
                    const updated = [...resume.education];
                    updated[idx].institution = e.target.value;
                    setResume({ ...resume, education: updated });
                  }}
                  className="p-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-semibold"
                />
                <input
                  type="text"
                  value={edu.year}
                  onChange={(e) => {
                    const updated = [...resume.education];
                    updated[idx].year = e.target.value;
                    setResume({ ...resume, education: updated });
                  }}
                  className="p-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-medium"
                />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* PREVIEW VIEW (ATS-OPTIMIZED SINGLE COLUMN TEMPLATE) */}
      <div
        className={`resume-sheet bg-white text-slate-900 p-8 sm:p-12 md:p-16 rounded-3xl shadow-xl border border-slate-200 font-sans max-w-4xl mx-auto ${
          activeTab === 'edit' ? 'hidden print:block' : 'block'
        }`}
      >
        {/* Resume Header */}
        <div className="text-center pb-6 border-b border-slate-900">
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-950 uppercase mb-1">
            {resume.personalInfo.fullName}
          </h1>
          <p className="text-sm font-semibold text-slate-700 mb-2">
            {resume.personalInfo.jobTitle}
          </p>
          <div className="flex items-center justify-center gap-3 text-xs text-slate-600 flex-wrap">
            <span>{resume.personalInfo.email}</span>
            <span>•</span>
            <span>{resume.personalInfo.phone}</span>
            <span>•</span>
            <span>{resume.personalInfo.location}</span>
            <span>•</span>
            <span>{resume.personalInfo.linkedin}</span>
          </div>
        </div>

        {/* Professional Summary */}
        <div className="py-5 border-b border-slate-200">
          <h2 className="text-xs font-extrabold uppercase tracking-widest text-slate-900 mb-2">
            Professional Summary
          </h2>
          <p className="text-xs text-slate-800 leading-relaxed font-normal">
            {resume.summary}
          </p>
        </div>

        {/* Technical Skills */}
        <div className="py-5 border-b border-slate-200 space-y-1.5">
          <h2 className="text-xs font-extrabold uppercase tracking-widest text-slate-900 mb-2">
            Core Competencies & Technical Skills
          </h2>
          <p className="text-xs text-slate-800">
            <strong>Programming Languages:</strong> {resume.skills.languages.join(', ')}
          </p>
          <p className="text-xs text-slate-800">
            <strong>Frameworks & Libraries:</strong> {resume.skills.frameworks.join(', ')}
          </p>
          <p className="text-xs text-slate-800">
            <strong>Infrastructure & Tools:</strong> {resume.skills.tools.join(', ')}
          </p>
        </div>

        {/* Work Experience */}
        <div className="py-5 border-b border-slate-200">
          <h2 className="text-xs font-extrabold uppercase tracking-widest text-slate-900 mb-4">
            Professional Experience
          </h2>
          <div className="space-y-4">
            {resume.experience.map((exp) => (
              <div key={exp.id} className="space-y-1.5">
                <div className="flex justify-between items-baseline">
                  <h3 className="text-xs font-bold text-slate-950">
                    {exp.role} <span className="font-normal text-slate-600">| {exp.company}</span>
                  </h3>
                  <span className="text-[11px] font-semibold text-slate-600 font-mono">
                    {exp.duration}
                  </span>
                </div>
                <ul className="list-disc list-outside pl-4 space-y-1 text-xs text-slate-800">
                  {exp.highlights.filter(Boolean).map((h, i) => (
                    <li key={i}>{h}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        {/* Education */}
        <div className="py-5 border-b border-slate-200">
          <h2 className="text-xs font-extrabold uppercase tracking-widest text-slate-900 mb-3">
            Education
          </h2>
          {resume.education.map((edu) => (
            <div key={edu.id} className="flex justify-between items-baseline text-xs">
              <div>
                <strong className="text-slate-950">{edu.degree}</strong> – {edu.institution}
                {edu.details && <p className="text-[11px] text-slate-600 mt-0.5">{edu.details}</p>}
              </div>
              <span className="font-mono text-slate-600 font-medium">{edu.year}</span>
            </div>
          ))}
        </div>

        {/* Certifications & Achievements */}
        <div className="pt-5">
          <h2 className="text-xs font-extrabold uppercase tracking-widest text-slate-900 mb-2">
            Certifications & Honors
          </h2>
          <ul className="list-disc list-outside pl-4 space-y-1 text-xs text-slate-800">
            {resume.certifications.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
            {resume.achievements.map((a, i) => (
              <li key={i}>{a}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
