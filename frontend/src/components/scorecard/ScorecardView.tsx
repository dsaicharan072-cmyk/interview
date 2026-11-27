import React, { useState } from 'react';
import {
  Award,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ThumbsUp,
  Brain,
  Code2,
  MessageSquare,
  Cpu,
  Layers,
  ShieldAlert,
  ChevronDown,
  ChevronUp,
  Globe,
  Quote,
  Eye,
  ArrowLeft,
  Calendar,
  Sparkles,
  Info,
} from 'lucide-react';
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Tooltip,
} from 'recharts';

export interface QuestionBreakdownItem {
  question_id: string;
  idx: number;
  topic: string;
  kind: string;
  difficulty: string;
  prompt: string;
  hints_used: number;
  clarifications_used: number;
  tests_passed: number | null;
  tests_total: number | null;
  outcome: string; // 'Passed' | 'Partial' | 'Failed' | 'Evaluated'
  complexity_notes?: string;
}

export interface ScorecardData {
  id?: string;
  session_id: string;
  mode: 'published' | 'practice' | string;
  domain?: string;
  template_title?: string;
  started_at?: string;
  ended_at?: string;
  generated_at?: string;
  student?: {
    id?: string;
    name?: string;
    usn?: string;
    department?: string;
    year?: number;
    photo_path?: string;
  };
  config?: any;
  overall_score?: number;
  overall_recommendation: string; // 'Strong' | 'Good' | 'Borderline' | 'Needs Improvement'
  scores: Record<string, number>;
  summary: {
    strengths?: string[];
    improvement_areas?: string[];
    study_suggestions?: string[];
    verified_evidence?: string[];
    per_question_breakdown?: QuestionBreakdownItem[];
    languages_detected?: Record<string, number>;
    clarification_count?: number;
    evaluation_status?: string;
    partial_evaluation_note?: string;
  };
  integrity_summary?: {
    total_events: number;
    tab_switches: number;
    large_pastes: number;
    fullscreen_exits: number;
    total_hidden_duration_s: number;
    wording: string;
  } | null;
  turns?: Array<{
    idx: number;
    speaker: string;
    text: string;
    normalized_text?: string;
    language_detected?: string;
    stt_confidence?: number;
    created_at?: string;
  }>;
}

export interface ScorecardViewProps {
  scorecard: ScorecardData;
  readOnly?: boolean;
  onBack?: () => void;
}

export const ScorecardView: React.FC<ScorecardViewProps> = ({
  scorecard,
  readOnly = false,
  onBack,
}) => {
  const [showTranscript, setShowTranscript] = useState(false);
  const [transcriptFilter, setTranscriptFilter] = useState<'all' | 'interviewer' | 'candidate'>('all');

  const domain = (scorecard.domain || scorecard.config?.domain || 'dsa').toLowerCase();
  const scores = scorecard.scores || {};
  const summary = scorecard.summary || {};
  const isPractice = scorecard.mode === 'practice';
  const rec = scorecard.overall_recommendation || 'Borderline';
  const overall = scores.overall ?? scorecard.overall_score ?? 0;

  // Radar chart data mapping
  const radarData = [
    { dimension: 'Problem Solving', score: scores.problem_solving ?? 0, fullMark: 10 },
    { dimension: 'Code Quality', score: scores.code_quality ?? 0, fullMark: 10 },
    { dimension: 'Complexity', score: scores.complexity_awareness ?? 0, fullMark: 10 },
    { dimension: 'Communication', score: scores.communication ?? 0, fullMark: 10 },
    { dimension: 'Concept Knowledge', score: scores.concept_knowledge ?? 0, fullMark: 10 },
  ];

  // Recommendation Badge Helper
  const getRecConfig = (recommendation: string) => {
    switch (recommendation) {
      case 'Strong':
        return {
          icon: Award,
          color: 'text-emerald-700',
          bg: 'bg-emerald-50',
          border: 'border-emerald-200',
          label: 'Strong Recommendation',
          desc: 'Exemplary problem decomposition, verified algorithmic correctness, and clear technical communication.',
        };
      case 'Good':
        return {
          icon: ThumbsUp,
          color: 'text-sky-700',
          bg: 'bg-sky-50',
          border: 'border-sky-200',
          label: 'Good Recommendation',
          desc: 'Solid technical skills and working solutions with minor hints or edge cases to polish.',
        };
      case 'Borderline':
        return {
          icon: AlertTriangle,
          color: 'text-amber-700',
          bg: 'bg-amber-50',
          border: 'border-amber-200',
          label: 'Borderline Recommendation',
          desc: 'Foundational understanding present, but required significant hints or had partial test pass rates.',
        };
      default:
        return {
          icon: XCircle,
          color: 'text-rose-700',
          bg: 'bg-rose-50',
          border: 'border-rose-200',
          label: 'Needs Improvement',
          desc: 'Incomplete implementation or struggles in core algorithmic logic requiring targeted study.',
        };
    }
  };

  const recConfig = getRecConfig(rec);
  const RecIcon = recConfig.icon;

  const dimensionWeights: Record<string, { dsa: string; web: string; icon: any; label: string }> = {
    problem_solving: {
      dsa: '30%',
      web: '10%',
      icon: Brain,
      label: 'Problem Solving',
    },
    code_quality: {
      dsa: '35%',
      web: '30%',
      icon: Code2,
      label: 'Code Quality',
    },
    complexity_awareness: {
      dsa: '15%',
      web: '10%',
      icon: Cpu,
      label: 'Complexity Awareness',
    },
    communication: {
      dsa: '10%',
      web: '20%',
      icon: MessageSquare,
      label: 'Communication',
    },
    concept_knowledge: {
      dsa: '10%',
      web: '30%',
      icon: Layers,
      label: 'Concept Knowledge',
    },
  };

  const filteredTurns = (scorecard.turns || []).filter((turn) => {
    if (transcriptFilter === 'all') return true;
    return turn.speaker === transcriptFilter;
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6 pb-12 text-slate-800">
      {/* Read-Only Observation Banner */}
      {readOnly && (
        <div className="flex items-center justify-between rounded-2xl border border-sky-200 bg-sky-50 px-5 py-3 text-sky-900 shadow-sm">
          <div className="flex items-center gap-3">
            <Eye className="h-5 w-5 text-sky-600 shrink-0" />
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-sky-700">
                Read-Only Observation Portal
              </p>
              <p className="text-xs text-slate-600">
                Viewing official candidate scorecard. This view is read-only and all views are logged to the immutable audit trail.
              </p>
            </div>
          </div>
          <span className="rounded-full bg-sky-100 px-3 py-1 text-[11px] font-semibold text-sky-800 border border-sky-200">
            Read-only
          </span>
        </div>
      )}

      {/* Navigation & Header */}
      <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-md shadow-sky-500/5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            {onBack && (
              <button
                type="button"
                onClick={onBack}
                className="rounded-xl border border-sky-200 bg-sky-50 p-2 text-sky-700 transition hover:bg-sky-100 hover:text-sky-900"
                title="Go back"
              >
                <ArrowLeft className="h-5 w-5" />
              </button>
            )}
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-sky-700 border border-sky-200">
              <Award className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                    isPractice
                      ? 'bg-sky-50 text-sky-700 border border-sky-200'
                      : 'bg-amber-50 text-amber-700 border border-amber-200'
                  }`}
                >
                  {isPractice ? 'Practice Session' : 'Published Assessment'}
                </span>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-semibold uppercase text-slate-700 border border-slate-200">
                  {domain.toUpperCase()}
                </span>
                {scorecard.generated_at && (
                  <span className="text-[11px] text-slate-500 flex items-center gap-1">
                    <Calendar className="h-3 w-3" />
                    {new Date(scorecard.generated_at).toLocaleDateString()}
                  </span>
                )}
              </div>
              <h1 className="mt-1 text-2xl font-extrabold text-slate-900">
                {scorecard.template_title || `${domain.toUpperCase()} Technical Interview`}
              </h1>
            </div>
          </div>

          {/* Student Profile Info (if available) */}
          {scorecard.student && (
            <div className="rounded-2xl border border-sky-100 bg-sky-50/60 p-3 px-5 text-right">
              <p className="text-xs font-semibold text-slate-900">{scorecard.student.name || 'Candidate'}</p>
              <p className="text-[11px] font-mono text-slate-500">
                {scorecard.student.usn ? `USN: ${scorecard.student.usn}` : ''}
                {scorecard.student.department ? ` • ${scorecard.student.department}` : ''}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Partial Evaluation Fallback Alert (SPEC §12) */}
      {(summary.evaluation_status === 'partial_evaluation' || summary.partial_evaluation_note) && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-amber-800 flex items-start gap-3">
          <Info className="h-5 w-5 shrink-0 text-amber-600 mt-0.5" />
          <div className="text-xs">
            <span className="font-bold uppercase tracking-wide">Notice: </span>
            {summary.partial_evaluation_note || 'Partial evaluation: Automated rules-based assessment applied.'}
          </div>
        </div>
      )}

      {/* Recommendation Hero & Radar Chart Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Recommendation Hero Card */}
        <div
          className={`lg:col-span-5 flex flex-col justify-between rounded-3xl border ${recConfig.border} ${recConfig.bg} p-6 sm:p-8 shadow-md relative overflow-hidden`}
        >
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Overall Evaluation
              </span>
              <div className={`flex h-10 w-10 items-center justify-center rounded-2xl bg-white ${recConfig.color} border ${recConfig.border} shadow-sm`}>
                <RecIcon className="h-6 w-6" />
              </div>
            </div>

            <div>
              <div className={`text-3xl font-black tracking-tight ${recConfig.color}`}>
                {rec}
              </div>
              <p className="mt-2 text-xs text-slate-600 leading-relaxed">
                {recConfig.desc}
              </p>
            </div>
          </div>

          <div className="mt-8 pt-6 border-t border-sky-100">
            <div className="flex items-baseline justify-between">
              <span className="text-xs font-medium text-slate-600 uppercase tracking-wider">
                Deterministic Weighted Score
              </span>
              <div className="flex items-baseline gap-1">
                <span className="font-mono text-4xl font-extrabold text-slate-900">
                  {overall.toFixed(1)}
                </span>
                <span className="text-sm font-semibold text-slate-500">/ 10</span>
              </div>
            </div>
          </div>
        </div>

        {/* 5-Dimension Radar Chart */}
        <div className="lg:col-span-7 rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-md shadow-sky-500/5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-800">
                Evaluation Radar (0 - 10)
              </h2>
              <p className="text-xs text-slate-500">Performance across core engineering dimensions</p>
            </div>
            <span className="text-[11px] font-mono text-sky-700 bg-sky-50 px-2.5 py-1 rounded-lg border border-sky-200">
              {domain.toUpperCase()} Weights
            </span>
          </div>

          <div className="my-2 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                <PolarGrid stroke="#e2e8f0" strokeDasharray="3 3" />
                <PolarAngleAxis
                  dataKey="dimension"
                  tick={{ fill: '#475569', fontSize: 11, fontWeight: 500 }}
                />
                <PolarRadiusAxis
                  angle={30}
                  domain={[0, 10]}
                  stroke="#cbd5e1"
                  tick={{ fill: '#64748b', fontSize: 10 }}
                />
                <Radar
                  name="Score"
                  dataKey="score"
                  stroke="#0284c7"
                  fill="#38bdf8"
                  fillOpacity={0.4}
                />
                <Tooltip
                  content={({ payload }) => {
                    if (!payload || !payload[0]) return null;
                    const item = payload[0].payload;
                    return (
                      <div className="rounded-xl border border-sky-100 bg-white p-2.5 text-xs shadow-lg">
                        <span className="font-bold text-slate-900">{item.dimension}: </span>
                        <span className="font-mono font-semibold text-sky-600">
                          {item.score} / 10
                        </span>
                      </div>
                    );
                  }}
                />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Dimension Progress Bars */}
      <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-md shadow-sky-500/5">
        <h2 className="text-sm font-bold uppercase tracking-wider text-slate-800 mb-6">
          Dimension Breakdown & Weights
        </h2>
        <div className="space-y-4">
          {Object.entries(dimensionWeights).map(([key, config]) => {
            const score = scores[key] ?? 0;
            const weight = domain === 'web' ? config.web : config.dsa;
            const Icon = config.icon;

            return (
              <div
                key={key}
                className="rounded-2xl border border-sky-100 bg-sky-50/40 p-4 transition hover:border-sky-200"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-sky-100 text-sky-700">
                      <Icon className="h-4 w-4" />
                    </div>
                    <span className="text-xs font-semibold text-slate-800">{config.label}</span>
                    <span className="text-[10px] text-slate-500 font-mono bg-white px-2 py-0.5 rounded border border-sky-100">
                      Weight: {weight}
                    </span>
                  </div>
                  <div className="flex items-center gap-1 font-mono text-xs">
                    <span className="font-bold text-slate-900">{score.toFixed(1)}</span>
                    <span className="text-slate-500">/ 10</span>
                  </div>
                </div>

                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                  <div
                    className={`h-full transition-all duration-500 ${
                      score >= 8.0
                        ? 'bg-emerald-500'
                        : score >= 6.5
                        ? 'bg-sky-600'
                        : score >= 5.0
                        ? 'bg-amber-500'
                        : 'bg-rose-500'
                    }`}
                    style={{ width: `${Math.min(100, Math.max(0, score * 10))}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Per-Question Breakdown (SPEC §12.3) */}
      {summary.per_question_breakdown && summary.per_question_breakdown.length > 0 && (
        <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-md shadow-sky-500/5">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-800">
                Per-Question Breakdown
              </h2>
              <p className="text-xs text-slate-500">
                Detailed outcomes, hints, test pass rates, and complexity analysis
              </p>
            </div>
            <span className="rounded-lg bg-sky-50 px-3 py-1 text-xs font-mono text-sky-700 border border-sky-200">
              {summary.per_question_breakdown.length} Question(s)
            </span>
          </div>

          <div className="space-y-4">
            {summary.per_question_breakdown.map((q, idx) => {
              const isPassed = q.outcome === 'Passed';
              const isPartial = q.outcome === 'Partial';
              const isFailed = q.outcome === 'Failed';

              return (
                <div
                  key={q.question_id || idx}
                  className="rounded-2xl border border-sky-100 bg-sky-50/30 p-5 space-y-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-sky-100 font-mono text-xs font-bold text-sky-700">
                        Q{idx + 1}
                      </span>
                      <span className="text-xs font-bold text-slate-900">{q.topic}</span>
                      <span className="rounded bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-600 border border-sky-100">
                        {q.difficulty}
                      </span>
                    </div>

                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded-full px-3 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                          isPassed
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : isPartial
                            ? 'bg-amber-50 text-amber-700 border border-amber-200'
                            : isFailed
                            ? 'bg-rose-50 text-rose-700 border border-rose-200'
                            : 'bg-sky-50 text-sky-700 border border-sky-200'
                        }`}
                      >
                        {q.outcome}
                      </span>
                    </div>
                  </div>

                  {q.prompt && (
                    <p className="text-xs text-slate-600 line-clamp-2 italic">
                      "{q.prompt}"
                    </p>
                  )}

                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 pt-2 border-t border-sky-100 text-[11px]">
                    <div>
                      <span className="text-slate-500 block">Tests Passed</span>
                      <span className="font-mono font-bold text-slate-800">
                        {q.tests_total !== null && q.tests_total !== undefined
                          ? `${q.tests_passed || 0} / ${q.tests_total}`
                          : 'N/A (Concept)'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Hints Used</span>
                      <span
                        className={`font-mono font-bold ${
                          q.hints_used > 0 ? 'text-amber-600' : 'text-slate-800'
                        }`}
                      >
                        {q.hints_used}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Clarifications</span>
                      <span className="font-mono font-bold text-slate-800">
                        {q.clarifications_used || 0}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Complexity Bounds</span>
                      <span className="text-slate-700 truncate block" title={q.complexity_notes}>
                        {q.complexity_notes || 'Standard'}
                      </span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Strengths, Improvement Areas & Study Suggestions (SPEC §12.2) */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        {/* Strengths Card */}
        <div className="rounded-3xl border border-sky-100 bg-white p-6 shadow-md shadow-sky-500/5 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                <CheckCircle2 className="h-4 w-4" />
              </div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                Strengths
              </h3>
            </div>
            <ul className="space-y-2.5 text-xs text-slate-700">
              {(summary.strengths || ['Structured problem solving', 'Clean modular code']).map(
                (str, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="mt-1 h-1.5 w-1.5 rounded-full bg-emerald-500 shrink-0" />
                    <span>{str}</span>
                  </li>
                )
              )}
            </ul>
          </div>

          {/* Verified Evidence Quotes */}
          {summary.verified_evidence && summary.verified_evidence.length > 0 && (
            <div className="mt-5 pt-4 border-t border-sky-100 space-y-2">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1">
                <Quote className="h-3 w-3 text-slate-400" />
                Verified Transcript Quotes
              </span>
              {summary.verified_evidence.map((quote, idx) => (
                <div
                  key={idx}
                  className="rounded-xl bg-sky-50/50 p-2.5 text-[11px] text-slate-700 italic border border-sky-100"
                >
                  "{quote}"
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Improvement Areas Card */}
        <div className="rounded-3xl border border-sky-100 bg-white p-6 shadow-md shadow-sky-500/5">
          <div className="flex items-center gap-2 mb-4">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-amber-50 text-amber-700">
              <AlertTriangle className="h-4 w-4" />
            </div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-amber-700">
              Areas to Improve
            </h3>
          </div>
          <ul className="space-y-2.5 text-xs text-slate-700">
            {(summary.improvement_areas || ['Review space complexity considerations for scale']).map(
              (area, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1 h-1.5 w-1.5 rounded-full bg-amber-500 shrink-0" />
                  <span>{area}</span>
                </li>
              )
            )}
          </ul>
        </div>

        {/* Study Suggestions Card */}
        <div className="rounded-3xl border border-sky-100 bg-white p-6 shadow-md shadow-sky-500/5">
          <div className="flex items-center gap-2 mb-4">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-sky-50 text-sky-700">
              <Sparkles className="h-4 w-4" />
            </div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-sky-700">
              Recommended Topics
            </h3>
          </div>
          <ul className="space-y-2.5 text-xs text-slate-700">
            {(summary.study_suggestions || ['Practice edge-case handling', 'Review time complexity optimizations']).map(
              (topic, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1 h-1.5 w-1.5 rounded-full bg-sky-600 shrink-0" />
                  <span>{topic}</span>
                </li>
              )
            )}
          </ul>
        </div>
      </div>

      {/* Informational Indicators: Languages Detected (SPEC §9.1) */}
      <div className="rounded-3xl border border-sky-100 bg-white p-5 px-6 shadow-md shadow-sky-500/5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-sky-50 text-sky-700">
            <Globe className="h-4 w-4" />
          </div>
          <div>
            <span className="text-xs font-bold text-slate-900 block">
              Languages Detected (Informational)
            </span>
            <span className="text-[11px] text-slate-500">
              Assessed strictly on technical merit. Candidate language or dialect never alters scoring.
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {summary.languages_detected && Object.keys(summary.languages_detected).length > 0 ? (
            Object.entries(summary.languages_detected).map(([lang, count]) => (
              <span
                key={lang}
                className="rounded-full bg-sky-50 px-3 py-1 font-mono text-[11px] font-semibold text-sky-800 border border-sky-200"
              >
                {lang.toUpperCase()}: {count} utterance(s)
              </span>
            ))
          ) : (
            <span className="rounded-full bg-sky-50 px-3 py-1 font-mono text-[11px] text-sky-700 border border-sky-200">
              EN: 100%
            </span>
          )}
        </div>
      </div>

      {/* Proctoring Integrity Summary (SPEC §13) - PUBLISHED ONLY */}
      {!isPractice && (
        <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-md shadow-sky-500/5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-amber-50 text-amber-700 border border-amber-200">
                <ShieldAlert className="h-5 w-5" />
              </div>
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-amber-700">
                  Proctoring Telemetry
                </span>
                <h2 className="text-base font-bold text-slate-900">Integrity Summary</h2>
              </div>
            </div>

            <span className="rounded-full bg-slate-100 px-3 py-1 text-[11px] text-slate-600 border border-slate-200">
              Published Assessment Only
            </span>
          </div>

          {/* Plain Wording Banner per SPEC §13 */}
          <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-4 text-xs font-medium text-slate-700">
            <p className="leading-relaxed">
              {scorecard.integrity_summary?.wording ||
                'No integrity flags recorded during the session.'}
            </p>
          </div>

          {/* Metric Badges */}
          {scorecard.integrity_summary && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 text-center">
              <div className="rounded-2xl border border-sky-100 bg-sky-50/30 p-3">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">Tab Switches</span>
                <span className="font-mono text-base font-bold text-slate-900">
                  {scorecard.integrity_summary.tab_switches}
                </span>
              </div>
              <div className="rounded-2xl border border-sky-100 bg-sky-50/30 p-3">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">Total Hidden Time</span>
                <span className="font-mono text-base font-bold text-slate-900">
                  {scorecard.integrity_summary.total_hidden_duration_s} s
                </span>
              </div>
              <div className="rounded-2xl border border-sky-100 bg-sky-50/30 p-3">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">Large Pastes (≥ 150)</span>
                <span className="font-mono text-base font-bold text-slate-900">
                  {scorecard.integrity_summary.large_pastes}
                </span>
              </div>
              <div className="rounded-2xl border border-sky-100 bg-sky-50/30 p-3">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">Fullscreen Exits</span>
                <span className="font-mono text-base font-bold text-slate-900">
                  {scorecard.integrity_summary.fullscreen_exits}
                </span>
              </div>
            </div>
          )}

          <p className="text-[11px] text-slate-500 italic">
            * Events are immutable audit records for faculty review and never change computed scores directly.
          </p>
        </div>
      )}

      {/* Transcript View Accordion (SPEC §12) */}
      <div className="rounded-3xl border border-sky-100 bg-white shadow-md shadow-sky-500/5 overflow-hidden">
        <button
          type="button"
          onClick={() => setShowTranscript(!showTranscript)}
          className="flex w-full items-center justify-between p-6 text-left hover:bg-sky-50/50 transition"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-700">
              <MessageSquare className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900">Session Transcript</h2>
              <p className="text-xs text-slate-500">
                {scorecard.turns ? `${scorecard.turns.length} utterances recorded` : 'View conversation turns'}
              </p>
            </div>
          </div>
          {showTranscript ? (
            <ChevronUp className="h-5 w-5 text-slate-500" />
          ) : (
            <ChevronDown className="h-5 w-5 text-slate-500" />
          )}
        </button>

        {showTranscript && (
          <div className="border-t border-sky-100 bg-sky-50/30 p-6 space-y-4">
            {/* Filter Pills */}
            <div className="flex gap-2">
              {(['all', 'interviewer', 'candidate'] as const).map((filter) => (
                <button
                  key={filter}
                  onClick={() => setTranscriptFilter(filter)}
                  className={`rounded-xl px-3 py-1 text-[11px] font-semibold capitalize transition ${
                    transcriptFilter === filter
                      ? 'bg-sky-600 text-white shadow-sm'
                      : 'bg-white text-slate-600 border border-sky-200 hover:text-slate-900'
                  }`}
                >
                  {filter}
                </button>
              ))}
            </div>

            {/* Turns List */}
            <div className="max-h-96 overflow-y-auto space-y-3 pr-2">
              {filteredTurns.length === 0 ? (
                <div className="text-center py-6 text-xs text-slate-500">
                  No utterances recorded.
                </div>
              ) : (
                filteredTurns.map((turn) => {
                  const isInterviewer = turn.speaker === 'interviewer';
                  return (
                    <div
                      key={turn.idx}
                      className={`rounded-2xl p-3 text-xs leading-relaxed ${
                        isInterviewer
                          ? 'border border-blue-200 bg-blue-50/80 text-slate-800 ml-4'
                          : 'border border-sky-200 bg-white text-slate-800 mr-4'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span
                          className={`font-bold uppercase tracking-wider text-[10px] ${
                            isInterviewer ? 'text-sky-700' : 'text-emerald-700'
                          }`}
                        >
                          {isInterviewer ? 'AI Interviewer' : 'Candidate'}
                        </span>
                        {turn.language_detected && (
                          <span className="text-[10px] font-mono text-slate-500 uppercase">
                            [{turn.language_detected}]
                          </span>
                        )}
                      </div>
                      <p>{turn.text}</p>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
export default ScorecardView;
