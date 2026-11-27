import React, { useState } from 'react';
import { X, Sparkles } from 'lucide-react';

interface QuestionPreviewData {
  title: string;
  domain: string;
  topic: string;
  difficulty: string;
  kind: string;
  statement: string;
  input_format?: string;
  output_format?: string;
  examples: Array<{ input: string; output: string; explanation?: string }>;
  constraints: string[];
  starter_code: Record<string, string>;
  rubric_snippet: Record<string, string>;
}

interface SampleQuestionModalProps {
  question: QuestionPreviewData;
  onClose: () => void;
}

export const SampleQuestionModal: React.FC<SampleQuestionModalProps> = ({
  question,
  onClose,
}) => {
  const languages = Object.keys(question.starter_code);
  const [selectedLang, setSelectedLang] = useState<string>(languages[0] || 'python');

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm overflow-y-auto">
      <div className="my-8 w-full max-w-3xl overflow-hidden rounded-3xl border border-sky-100 bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-sky-100 bg-sky-50/60 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700 border border-sky-200">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded bg-sky-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-800 border border-sky-200">
                  AI Generated Preview
                </span>
                <span className="text-xs text-slate-500">• Topic: {question.topic}</span>
              </div>
              <h2 className="text-base font-bold text-slate-900">{question.title}</h2>
            </div>
          </div>

          <button
            onClick={onClose}
            className="rounded-xl p-1.5 text-slate-400 transition hover:bg-sky-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="max-h-[75vh] overflow-y-auto p-6 space-y-5 text-xs text-slate-700">
          {/* Metadata Badges */}
          <div className="flex flex-wrap gap-2">
            <span className="rounded-lg bg-sky-50 border border-sky-100 px-2.5 py-1 font-semibold text-slate-700">
              Domain: <span className="uppercase text-sky-700">{question.domain}</span>
            </span>
            <span className="rounded-lg bg-emerald-50 border border-emerald-100 px-2.5 py-1 font-semibold text-slate-700">
              Difficulty: <span className="capitalize text-emerald-700">{question.difficulty}</span>
            </span>
            <span className="rounded-lg bg-blue-50 border border-blue-100 px-2.5 py-1 font-semibold text-slate-700">
              Kind: <span className="font-mono text-blue-700">{question.kind}</span>
            </span>
          </div>

          {/* Statement */}
          <div className="rounded-2xl border border-sky-100 bg-sky-50/40 p-4">
            <h4 className="font-bold text-slate-900 mb-2">Problem Statement</h4>
            <p className="whitespace-pre-line leading-relaxed text-slate-700">
              {question.statement}
            </p>
          </div>

          {/* Examples */}
          {question.examples.length > 0 && (
            <div className="space-y-2">
              <h4 className="font-bold text-slate-900">Examples</h4>
              {question.examples.map((ex, idx) => (
                <div key={idx} className="rounded-xl border border-sky-100 bg-white p-3 font-mono text-[11px] shadow-sm">
                  <p className="text-slate-600"><strong className="text-slate-800">Input:</strong> {ex.input}</p>
                  <p className="text-slate-600"><strong className="text-slate-800">Output:</strong> {ex.output}</p>
                  {ex.explanation && (
                    <p className="mt-1 font-sans text-slate-500 text-[10px]">
                      Explanation: {ex.explanation}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Constraints */}
          {question.constraints.length > 0 && (
            <div>
              <h4 className="font-bold text-slate-900 mb-1.5">Constraints</h4>
              <ul className="list-disc pl-4 space-y-0.5 font-mono text-[11px] text-slate-600">
                {question.constraints.map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Starter Code Tabs */}
          {languages.length > 0 && (
            <div>
              <div className="flex items-center justify-between mb-2">
                <h4 className="font-bold text-slate-900">Starter Code Provided to Candidate</h4>
                <div className="flex gap-1.5">
                  {languages.map((lang) => (
                    <button
                      key={lang}
                      onClick={() => setSelectedLang(lang)}
                      className={`rounded-lg px-2.5 py-1 text-[10px] font-semibold uppercase transition ${
                        selectedLang === lang
                          ? 'bg-sky-600 text-white shadow-sm'
                          : 'bg-sky-50 text-slate-600 border border-sky-100 hover:text-slate-900'
                      }`}
                    >
                      {lang}
                    </button>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 font-mono text-[11px] text-sky-300 overflow-x-auto shadow-inner">
                <pre>{question.starter_code[selectedLang]}</pre>
              </div>
            </div>
          )}

          {/* Rubric Snippet */}
          {Object.keys(question.rubric_snippet).length > 0 && (
            <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-4">
              <h4 className="font-bold text-sky-800 mb-2">AI Evaluation Rubric Criteria</h4>
              <div className="space-y-1.5 text-[11px]">
                {Object.entries(question.rubric_snippet).map(([level, desc]) => (
                  <p key={level}>
                    <strong className="capitalize text-slate-800">{level}:</strong>{' '}
                    <span className="text-slate-600">{desc}</span>
                  </p>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex justify-end border-t border-sky-100 bg-sky-50/60 px-6 py-4">
          <button
            onClick={onClose}
            className="rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500"
          >
            Done Previewing
          </button>
        </div>
      </div>
    </div>
  );
};
export default SampleQuestionModal;
