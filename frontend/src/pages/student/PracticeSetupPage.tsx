import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { ConsentModal } from '../../components/interview/ConsentModal';
import { MicCheckModal } from '../../components/interview/MicCheckModal';
import {
  Sparkles,
  Code2,
  Globe,
  Play,
  Check,
  AlertCircle,
  ArrowRight,
} from 'lucide-react';

interface TopicCatalogue {
  dsa_topics: string[];
  web_topics: string[];
}

export const PracticeSetupPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [domain, setDomain] = useState<'dsa' | 'web'>('dsa');
  const [catalogue, setCatalogue] = useState<TopicCatalogue>({
    dsa_topics: [
      'arrays',
      'strings',
      'hashing',
      'two pointers & sliding window',
      'sorting & searching',
      'recursion & backtracking',
      'linked lists',
      'stacks & queues',
      'trees & BST',
      'heaps',
      'graphs (BFS/DFS)',
      'greedy',
      'dynamic programming (basics)',
      'bit manipulation',
      'complexity analysis',
      'language fundamentals (C/C++)',
      'language fundamentals (Python)',
    ],
    web_topics: [
      'HTML & semantic markup',
      'CSS (flexbox, grid, responsive)',
      'JavaScript (closures, scope, async/promises, DOM, ES6+)',
      'React (components, props/state, hooks, effects, rendering)',
      'Node.js (event loop, modules, fs, streams)',
      'Express (routing, middleware, REST design, JWT auth, error handling)',
      'MongoDB (CRUD, aggregation, indexing, schema design)',
      'HTTP & web security basics',
    ],
  });

  const [selectedTopics, setSelectedTopics] = useState<string[]>([
    'arrays',
    'two pointers & sliding window',
  ]);
  const [difficulty, setDifficulty] = useState<'easy' | 'medium' | 'hard'>('medium');
  const [seniority, setSeniority] = useState<'fresher' | 'junior' | 'mid'>('fresher');
  const [questionBudget, setQuestionBudget] = useState<number>(4);

  const [validationError, setValidationError] = useState<string | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  // Modals
  const [isConsentOpen, setIsConsentOpen] = useState(false);
  const [isMicCheckOpen, setIsMicCheckOpen] = useState(false);

  useEffect(() => {
    apiRequest<any>('/students/topics')
      .then((res) => {
        if (res.dsa_topics && res.web_topics) {
          setCatalogue({
            dsa_topics: res.dsa_topics,
            web_topics: res.web_topics,
          });
        }
      })
      .catch(() => {});
  }, []);

  const handleDomainChange = (newDomain: 'dsa' | 'web') => {
    setDomain(newDomain);
    const defaults =
      newDomain === 'dsa'
        ? [catalogue.dsa_topics[0], catalogue.dsa_topics[1]]
        : [catalogue.web_topics[0], catalogue.web_topics[1]];
    setSelectedTopics(defaults);
  };

  const toggleTopic = (topic: string) => {
    if (selectedTopics.includes(topic)) {
      if (selectedTopics.length > 1) {
        setSelectedTopics(selectedTopics.filter((t) => t !== topic));
      }
    } else {
      setSelectedTopics([...selectedTopics, topic]);
    }
  };

  const handleStartPractice = async () => {
    setValidationError(null);
    if (selectedTopics.length === 0) {
      setValidationError('Please select at least one topic from the catalogue.');
      return;
    }

    setIsValidating(true);
    try {
      await apiRequest('/students/practice/validate', {
        method: 'POST',
        body: JSON.stringify({
          domain,
          topics: selectedTopics,
          difficulty,
          seniority,
          question_budget: questionBudget,
        }),
      });

      // Validated successfully; check consent
      const consentKey = `interview_consent_given_${user?.id}`;
      const alreadyAgreed = localStorage.getItem(consentKey) === 'true';

      if (!alreadyAgreed) {
        setIsConsentOpen(true);
      } else {
        setIsMicCheckOpen(true);
      }
    } catch (err: any) {
      if (err?.message?.toLowerCase().includes('not authenticated') || err?.status === 401) {
        setValidationError('Your login session has expired. Redirecting to login...');
        setTimeout(() => navigate('/login'), 1500);
        return;
      }
      setValidationError(err?.message || 'Configuration validation failed.');
    } finally {
      setIsValidating(false);
    }
  };

  const handleConsentAgreed = () => {
    if (user?.id) {
      localStorage.setItem(`interview_consent_given_${user.id}`, 'true');
    }
    setIsConsentOpen(false);
    setIsMicCheckOpen(true);
  };

  const handleEnterInterview = async () => {
    try {
      const res = await apiRequest<{ id: string; session_id?: string; mode: string }>(
        '/sessions/practice',
        {
          method: 'POST',
          body: JSON.stringify({
            domain,
            topics: selectedTopics,
            difficulty,
            seniority,
            question_budget: questionBudget,
          }),
        }
      );
      setIsMicCheckOpen(false);
      const activeSessionId = res.id || res.session_id;
      navigate(`/interview/${activeSessionId}`);
    } catch (err: any) {
      if (err?.message?.toLowerCase().includes('not authenticated') || err?.status === 401) {
        alert('Your login session has expired. Redirecting to login...');
        navigate('/login');
        return;
      }
      alert(err?.message || 'Could not launch practice session.');
    }
  };

  const availableTopics = domain === 'dsa' ? catalogue.dsa_topics : catalogue.web_topics;

  return (
    <div className="mx-auto max-w-4xl space-y-8 animate-fade-in pb-12">
      {/* Header Banner */}
      <div className="rounded-3xl border border-sky-100 bg-gradient-to-r from-sky-50 via-white to-blue-50/60 p-8 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-sky-600">
              Personalized Practice Mode
            </span>
            <h1 className="text-2xl font-extrabold text-slate-800 tracking-tight">Configure Practice Interview</h1>
          </div>
        </div>
        <p className="mt-3 text-xs text-slate-500 leading-relaxed max-w-2xl">
          Practice sessions are <strong>unlimited</strong>, <strong>not time-based</strong>, and designed to help you prepare with AI guidance. Proctoring integrity events are <strong>never recorded</strong> in practice mode.
        </p>
      </div>

      {validationError && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800 flex items-center gap-2.5 shadow-sm">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{validationError}</span>
        </div>
      )}

      {/* Step 1: Domain Selection */}
      <div className="space-y-3">
        <label className="text-xs font-bold uppercase tracking-wider text-sky-800">
          Step 1 • Select Technical Domain
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <button
            type="button"
            onClick={() => handleDomainChange('dsa')}
            className={`flex items-start gap-4 rounded-3xl border p-5 text-left transition-all ${
              domain === 'dsa'
                ? 'border-sky-500 bg-sky-50/70 shadow-md shadow-sky-500/10'
                : 'border-sky-100 bg-white hover:border-sky-200 shadow-sm'
            }`}
          >
            <div
              className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl ${
                domain === 'dsa'
                  ? 'bg-sky-600 text-white shadow-md shadow-sky-600/20'
                  : 'bg-sky-50 text-sky-700'
              }`}
            >
              <Code2 className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-bold text-slate-800">Data Structures & Algorithms</p>
              <p className="mt-1 text-xs text-slate-500 leading-relaxed">
                Coding problems, algorithmic thinking, complexity analysis, and hands-on implementation.
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleDomainChange('web')}
            className={`flex items-start gap-4 rounded-3xl border p-5 text-left transition-all ${
              domain === 'web'
                ? 'border-sky-500 bg-sky-50/70 shadow-md shadow-sky-500/10'
                : 'border-sky-100 bg-white hover:border-sky-200 shadow-sm'
            }`}
          >
            <div
              className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl ${
                domain === 'web'
                  ? 'bg-sky-600 text-white shadow-md shadow-sky-600/20'
                  : 'bg-sky-50 text-sky-700'
              }`}
            >
              <Globe className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-bold text-slate-800">Full-Stack Web Development</p>
              <p className="mt-1 text-xs text-slate-500 leading-relaxed">
                React, DOM, REST APIs, Security, Async JavaScript, Node, and component architecture.
              </p>
            </div>
          </button>
        </div>
      </div>

      {/* Step 2: Topics Window Multi-select */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <label className="text-xs font-bold uppercase tracking-wider text-sky-800">
            Step 2 • Choose Window of Topics ({selectedTopics.length} selected)
          </label>
          <span className="text-[11px] text-slate-400">Click to select/deselect</span>
        </div>

        <div className="flex flex-wrap gap-2.5 rounded-3xl border border-sky-100 bg-white p-6 shadow-sm">
          {availableTopics.map((topic) => {
            const isSelected = selectedTopics.includes(topic);
            return (
              <button
                key={topic}
                type="button"
                onClick={() => toggleTopic(topic)}
                className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition-all ${
                  isSelected
                    ? 'bg-sky-600 text-white shadow-md shadow-sky-600/20'
                    : 'bg-sky-50/60 text-slate-600 border border-sky-100/80 hover:bg-sky-100 hover:text-sky-800'
                }`}
              >
                {isSelected && <Check className="h-3.5 w-3.5" />}
                <span>{topic}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Step 3: Difficulty, Seniority & Question Budget */}
      <div className="space-y-3">
        <label className="text-xs font-bold uppercase tracking-wider text-sky-800">
          Step 3 • Assessment Parameters
        </label>
        <div className="grid gap-6 rounded-3xl border border-sky-100 bg-white p-6 sm:grid-cols-3 shadow-sm">
          {/* Difficulty */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-700">Difficulty Band</label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value as any)}
              className="w-full rounded-2xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs text-slate-800 focus:border-sky-500 focus:ring-2 focus:ring-sky-100 focus:outline-none"
            >
              <option value="easy">Easy (Fundamentals & Core)</option>
              <option value="medium">Medium (Standard College Placement)</option>
              <option value="hard">Hard (Advanced / Competitive)</option>
            </select>
          </div>

          {/* Seniority */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-700">Target Seniority</label>
            <select
              value={seniority}
              onChange={(e) => setSeniority(e.target.value as any)}
              className="w-full rounded-2xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs text-slate-800 focus:border-sky-500 focus:ring-2 focus:ring-sky-100 focus:outline-none"
            >
              <option value="fresher">Fresher (Campus Graduate)</option>
              <option value="junior">Junior Developer (0-2 YOE)</option>
              <option value="mid">Mid-Level (3+ YOE)</option>
            </select>
          </div>

          {/* Question Budget Slider */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-bold text-slate-700">Question Budget</label>
              <span className="font-mono text-xs font-bold text-sky-600 bg-sky-50 px-2 py-0.5 rounded-lg border border-sky-200">
                {questionBudget} questions
              </span>
            </div>
            <input
              type="range"
              min={3}
              max={6}
              step={1}
              value={questionBudget}
              onChange={(e) => setQuestionBudget(parseInt(e.target.value, 10))}
              className="h-2 w-full cursor-pointer appearance-none rounded-lg bg-slate-200 accent-sky-600"
            />
            <div className="flex justify-between text-[10px] text-slate-400 font-medium">
              <span>3 (Quick)</span>
              <span>4 (Standard)</span>
              <span>6 (Comprehensive)</span>
            </div>
          </div>
        </div>
      </div>

      {/* Start Button */}
      <div className="flex justify-end pt-2">
        <button
          type="button"
          onClick={handleStartPractice}
          disabled={isValidating}
          className="flex items-center gap-2.5 rounded-2xl bg-sky-600 px-8 py-3.5 text-sm font-bold text-white shadow-lg shadow-sky-600/25 transition-all hover:bg-sky-500 hover:scale-[1.02] disabled:opacity-50"
        >
          <Play className="h-4 w-4 fill-current" />
          <span>Launch Practice Interview</span>
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>

      {/* Consent Screen Modal */}
      <ConsentModal
        isOpen={isConsentOpen}
        onAgree={handleConsentAgreed}
        onCancel={() => setIsConsentOpen(false)}
      />

      {/* Pre-Interview Mic Check Modal */}
      <MicCheckModal
        isOpen={isMicCheckOpen}
        onReady={handleEnterInterview}
        onCancel={() => setIsMicCheckOpen(false)}
        interviewTitle={`${domain.toUpperCase()} Practice Session`}
      />
    </div>
  );
};
