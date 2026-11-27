import React, { useState, useEffect, useRef, useCallback } from 'react';
import Editor from '@monaco-editor/react';
import {
  Play,
  CheckCircle2,
  Terminal,
  FileCode,
  Globe,
  AlertCircle,
  Eye,
  Loader2,
} from 'lucide-react';
import { WebTaskPreview } from './WebTaskPreview';

export interface QuestionData {
  id: string;
  kind: string;
  prompt: string;
  title?: string;
  starter_code: Record<string, string>;
  visible_tests: Array<{ input: string; expected_output?: string; explanation?: string }>;
  constraints?: string[];
  input_format?: string;
  output_format?: string;
}

export interface RunResultData {
  status: string;
  tests_passed: number;
  tests_total: number;
  stdout: string;
  stderr?: string;
}

export interface SubmitResultData {
  status: string;
  tests_passed: number;
  tests_total: number;
  passed: boolean;
  failed_categories?: string[];
}

export interface CodeEditorPanelProps {
  question: QuestionData | null;
  selectedLanguage: string;
  onLanguageChange: (lang: string) => void;
  code: string;
  onCodeChange: (code: string) => void;
  onRunCode: (stdin?: string) => void;
  onSubmitCode: () => void;
  onCodeSnapshot?: (code: string) => void;
  isRunning: boolean;
  isSubmitting: boolean;
  runResult: RunResultData | null;
  submitResult: SubmitResultData | null;
}

export const CodeEditorPanel: React.FC<CodeEditorPanelProps> = ({
  question,
  selectedLanguage,
  onLanguageChange,
  code,
  onCodeChange,
  onRunCode,
  onSubmitCode,
  onCodeSnapshot,
  isRunning,
  isSubmitting,
  runResult,
  submitResult,
}) => {
  const [activeTab, setActiveTab] = useState<'editor' | 'preview' | 'statement' | 'results'>('editor');
  const [customStdin, setCustomStdin] = useState('');
  const [monacoAvailable, setMonacoAvailable] = useState(true);

  const snapshotTimeoutRef = useRef<any>(null);

  useEffect(() => {
    if (runResult || submitResult) {
      setActiveTab('results');
    }
  }, [runResult, submitResult]);

  // Throttled code snapshot on pause (2s)
  const handleCodeEdit = useCallback(
    (newCode: string) => {
      onCodeChange(newCode);

      if (onCodeSnapshot) {
        if (snapshotTimeoutRef.current) {
          clearTimeout(snapshotTimeoutRef.current);
        }
        snapshotTimeoutRef.current = setTimeout(() => {
          onCodeSnapshot(newCode);
        }, 2000);
      }
    },
    [onCodeChange, onCodeSnapshot]
  );

  // Send code snapshot on blur
  const handleEditorBlur = () => {
    if (onCodeSnapshot) {
      if (snapshotTimeoutRef.current) {
        clearTimeout(snapshotTimeoutRef.current);
      }
      onCodeSnapshot(code);
    }
  };

  useEffect(() => {
    return () => {
      if (snapshotTimeoutRef.current) {
        clearTimeout(snapshotTimeoutRef.current);
      }
    };
  }, []);

  const isWebTask = question?.kind.startsWith('web_') ?? false;

  const monacoLanguage =
    selectedLanguage === 'cpp' || selectedLanguage === 'c'
      ? 'cpp'
      : selectedLanguage === 'javascript' || selectedLanguage === 'js'
      ? 'javascript'
      : selectedLanguage === 'python' || selectedLanguage === 'py'
      ? 'python'
      : 'plaintext';

  return (
    <div className="flex h-full flex-col bg-slate-50/70 text-slate-800 overflow-hidden">
      {/* Top Controls Bar */}
      <div className="flex h-12 shrink-0 items-center justify-between border-b border-sky-100 bg-white px-4 shadow-xs">
        {/* Navigation Tabs */}
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setActiveTab('editor')}
            className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition-all ${
              activeTab === 'editor'
                ? 'bg-sky-50 text-sky-800 border border-sky-200 shadow-xs'
                : 'text-slate-500 hover:text-sky-700 hover:bg-sky-50/50'
            }`}
          >
            <FileCode className="h-3.5 w-3.5 text-sky-600" />
            <span>Solution Code</span>
          </button>

          {isWebTask && (
            <button
              type="button"
              onClick={() => setActiveTab('preview')}
              className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition-all ${
                activeTab === 'preview'
                  ? 'bg-sky-600 text-white shadow-xs'
                  : 'text-slate-500 hover:text-sky-700 hover:bg-sky-50/50'
              }`}
            >
              <Globe className="h-3.5 w-3.5" />
              <span>Live Preview</span>
            </button>
          )}

          <button
            type="button"
            onClick={() => setActiveTab('statement')}
            className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition-all ${
              activeTab === 'statement'
                ? 'bg-sky-50 text-sky-800 border border-sky-200 shadow-xs'
                : 'text-slate-500 hover:text-sky-700 hover:bg-sky-50/50'
            }`}
          >
            <Eye className="h-3.5 w-3.5 text-sky-600" />
            <span>Problem Details</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('results')}
            className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition-all ${
              activeTab === 'results'
                ? 'bg-sky-50 text-sky-800 border border-sky-200 shadow-xs'
                : 'text-slate-500 hover:text-sky-700 hover:bg-sky-50/50'
            }`}
          >
            <Terminal className="h-3.5 w-3.5 text-sky-600" />
            <span>Output</span>
            {(runResult || submitResult) && (
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
            )}
          </button>
        </div>

        {/* Language Selection */}
        <div className="flex items-center gap-2">
          <label htmlFor="language-select" className="text-[11px] text-slate-500 font-semibold">
            Language:
          </label>
          <select
            id="language-select"
            value={selectedLanguage}
            onChange={(e) => onLanguageChange(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-1 text-[11px] font-semibold text-slate-700 focus:border-sky-500 focus:outline-none shadow-xs"
          >
            <option value="python">Python 3</option>
            <option value="javascript">JavaScript (Node)</option>
            <option value="cpp">C++ (GCC)</option>
            <option value="c">C (GCC)</option>
          </select>
        </div>
      </div>

      {/* Main Tab Area */}
      <div className="flex-1 overflow-hidden p-3.5 flex flex-col">
        {activeTab === 'editor' && (
          <div className="flex flex-1 flex-col space-y-3 overflow-hidden">
            {/* Editor Canvas */}
            <div
              className="flex-1 rounded-2xl border border-sky-100 bg-white overflow-hidden relative shadow-sm"
              onBlur={handleEditorBlur}
            >
              {monacoAvailable ? (
                <Editor
                  height="100%"
                  language={monacoLanguage}
                  value={code}
                  onChange={(val) => handleCodeEdit(val || '')}
                  theme="vs"
                  options={{
                    fontSize: 13,
                    fontFamily: '"Fira Code", monospace, Consolas, "Courier New"',
                    minimap: { enabled: false },
                    scrollBeyondLastLine: false,
                    automaticLayout: true,
                    lineNumbers: 'on',
                    tabSize: 4,
                    wordWrap: 'on',
                  }}
                  onMount={() => setMonacoAvailable(true)}
                  loading={
                    <div className="flex h-full items-center justify-center text-xs text-sky-700 font-medium">
                      Loading code editor...
                    </div>
                  }
                />
              ) : (
                <textarea
                  value={code}
                  onChange={(e) => handleCodeEdit(e.target.value)}
                  onBlur={handleEditorBlur}
                  spellCheck={false}
                  placeholder="// Write your technical solution here..."
                  className="h-full w-full resize-none bg-white p-4 font-mono text-xs text-slate-800 focus:outline-none leading-relaxed"
                />
              )}
            </div>
          </div>
        )}

        {activeTab === 'preview' && isWebTask && (
          <WebTaskPreview
            kind={question?.kind || 'web_html_css'}
            code={code}
            runResult={runResult}
            submitResult={submitResult}
          />
        )}

        {activeTab === 'statement' && (
          <div className="h-full space-y-4 overflow-y-auto pr-2 text-xs text-slate-600">
            <div className="rounded-2xl border border-sky-100 bg-white p-6 space-y-2.5 shadow-sm">
              <span className="rounded-lg bg-sky-100 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-800">
                {question?.kind.replace('_', ' ').toUpperCase()}
              </span>
              <h2 className="text-base font-extrabold text-slate-900 tracking-tight">
                {question?.title || 'Technical Question'}
              </h2>
              <p className="mt-2 text-slate-700 leading-relaxed whitespace-pre-wrap">
                {question?.prompt || 'Loading question statement...'}
              </p>
            </div>

            {question?.constraints && question.constraints.length > 0 && (
              <div className="rounded-2xl border border-sky-100 bg-white p-5 space-y-2 shadow-sm">
                <h4 className="font-bold text-slate-800 text-xs">Constraints</h4>
                <ul className="list-disc pl-4 space-y-1 text-slate-600">
                  {question.constraints.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}

            {question?.visible_tests && question.visible_tests.length > 0 && (
              <div className="space-y-3">
                <h4 className="font-bold text-slate-800 text-xs">Visible Examples</h4>
                {question.visible_tests.map((tc, idx) => (
                  <div
                    key={idx}
                    className="rounded-2xl border border-sky-100 bg-white p-4 space-y-2 font-mono text-[11px] shadow-sm"
                  >
                    <div>
                      <span className="text-slate-500 font-sans font-semibold">Sample Input:</span>
                      <pre className="mt-1 rounded-xl bg-sky-50/60 border border-sky-100 p-2.5 text-slate-800 overflow-x-auto">
                        {tc.input}
                      </pre>
                    </div>
                    {tc.expected_output && (
                      <div>
                        <span className="text-slate-500 font-sans font-semibold">Expected Output:</span>
                        <pre className="mt-1 rounded-xl bg-emerald-50 border border-emerald-100 p-2.5 text-emerald-800 overflow-x-auto">
                          {tc.expected_output}
                        </pre>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'results' && (
          <div className="h-full space-y-4 overflow-y-auto pr-2 text-xs">
            {runResult && (
              <div className="rounded-2xl border border-sky-100 bg-white p-6 space-y-3.5 shadow-sm">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Terminal className="h-4 w-4 text-sky-600" />
                    <h4 className="font-bold text-slate-800">Sample Run Outcome</h4>
                  </div>
                  <span
                    className={`rounded-full px-3 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                      runResult.status === 'passed'
                        ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                        : 'border border-rose-200 bg-rose-50 text-rose-700'
                    }`}
                  >
                    {runResult.status} ({runResult.tests_passed}/{runResult.tests_total} passed)
                  </span>
                </div>

                <div>
                  <span className="text-[10px] font-bold uppercase text-slate-500">Standard Output</span>
                  <pre className="mt-1 rounded-xl bg-slate-50 border border-slate-200 p-3.5 font-mono text-[11px] text-slate-800 overflow-x-auto whitespace-pre-wrap">
                    {runResult.stdout || '(No standard output generated)'}
                  </pre>
                </div>

                {runResult.stderr && (
                  <div>
                    <span className="text-[10px] font-bold uppercase text-rose-600">Error Logs</span>
                    <pre className="mt-1 rounded-xl bg-rose-50 border border-rose-200 p-3.5 font-mono text-[11px] text-rose-800 overflow-x-auto whitespace-pre-wrap">
                      {runResult.stderr}
                    </pre>
                  </div>
                )}
              </div>
            )}

            {submitResult && (
              <div className="rounded-2xl border border-sky-100 bg-white p-6 space-y-3.5 shadow-sm">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    {submitResult.passed ? (
                      <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                    ) : (
                      <AlertCircle className="h-5 w-5 text-amber-500" />
                    )}
                    <h4 className="font-bold text-slate-800">Official Submission Evaluation</h4>
                  </div>
                  <span
                    className={`rounded-full px-3 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                      submitResult.passed
                        ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                        : 'border border-amber-200 bg-amber-50 text-amber-800'
                    }`}
                  >
                    {submitResult.status} ({submitResult.tests_passed}/{submitResult.tests_total} tests)
                  </span>
                </div>

                <p className="text-xs text-slate-600 leading-relaxed">
                  {submitResult.passed
                    ? 'All test cases passed cleanly! Aria has registered your solution.'
                    : 'Your solution passed some tests but failed on hidden edge cases. You can refine your logic and re-submit.'}
                </p>

                {submitResult.failed_categories && submitResult.failed_categories.length > 0 && (
                  <div className="rounded-2xl border border-rose-200 bg-rose-50 p-3.5 text-[11px] text-rose-800 space-y-1">
                    <span className="font-bold text-rose-700">Failed Categories:</span>
                    <div className="flex gap-2 flex-wrap mt-1">
                      {submitResult.failed_categories.map((cat, i) => (
                        <span key={i} className="rounded-lg bg-rose-100 px-2.5 py-0.5 font-mono text-[10px] font-medium text-rose-800">
                          {cat}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {!runResult && !submitResult && (
              <div className="flex h-48 items-center justify-center text-slate-400 font-medium">
                No execution results yet. Click "Run Code" or "Submit Final".
              </div>
            )}
          </div>
        )}
      </div>

      {/* Bottom Execution Bar */}
      <div className="flex items-center justify-between border-t border-sky-100 bg-white px-4 py-3 shrink-0 shadow-xs">
        <div className="flex items-center gap-2">
          <input
            type="text"
            placeholder="Custom stdin (optional)..."
            value={customStdin}
            onChange={(e) => setCustomStdin(e.target.value)}
            className="w-56 rounded-xl border border-slate-200 bg-slate-50/50 px-3 py-1.5 text-xs text-slate-800 placeholder-slate-400 focus:border-sky-500 focus:outline-none font-mono"
          />
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => {
              setActiveTab('results');
              onRunCode(customStdin || undefined);
            }}
            disabled={isRunning || isSubmitting}
            className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50 hover:scale-[1.01] disabled:opacity-50"
          >
            {isRunning ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin text-sky-600" />
            ) : (
              <Play className="h-3.5 w-3.5 fill-current text-sky-600" />
            )}
            <span>{isRunning ? 'Running...' : 'Run Code'}</span>
          </button>

          <button
            type="button"
            onClick={() => {
              setActiveTab('results');
              onSubmitCode();
            }}
            disabled={isRunning || isSubmitting}
            className="flex items-center gap-2 rounded-xl bg-sky-600 px-5 py-2 text-xs font-bold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 hover:scale-[1.01] disabled:opacity-50"
          >
            {isSubmitting ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <CheckCircle2 className="h-3.5 w-3.5" />
            )}
            <span>{isSubmitting ? 'Submitting...' : 'Submit Final'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
