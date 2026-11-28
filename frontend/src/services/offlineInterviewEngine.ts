import type { QuestionData } from '../components/interview/CodeEditorPanel';
import type { ScorecardData, QuestionBreakdownItem } from '../components/scorecard/ScorecardView';
import { getMockDB, saveMockDB } from '../api/client';

export interface SimQuestion extends QuestionData {
  topic: string;
  difficulty: string;
  expectedKeywords: string[];
  hints: string[];
  followUpPrompt: string;
}

export interface QuestionEvalRecord {
  question: SimQuestion;
  answers: string[];
  hintsUsed: number;
  skipped: boolean;
  codeSubmitted: boolean;
  testsPassed: number;
  testsTotal: number;
  score10: number;
  matchedKeywords: string[];
}

const QUESTION_BANK: SimQuestion[] = [
  {
    id: 'q-two-sum',
    kind: 'coding',
    topic: 'arrays',
    difficulty: 'medium',
    title: 'Two Sum & Optimal Lookup',
    prompt:
      'Given an array of integers `nums` and an integer `target`, return indices of the two numbers such that they add up to `target`. Explain both the brute-force and optimal O(n) approach.',
    constraints: ['2 <= nums.length <= 10^4', '-10^9 <= nums[i] <= 10^9'],
    input_format: 'nums = [2, 7, 11, 15], target = 9',
    output_format: '[0, 1]',
    visible_tests: [
      { input: 'nums=[2,7,11,15], target=9', expected_output: '[0, 1]' },
      { input: 'nums=[3,2,4], target=6', expected_output: '[1, 2]' },
    ],
    starter_code: {
      python: 'def two_sum(nums, target):\n    # Write your O(n) solution here\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n\nprint(two_sum([2, 7, 11, 15], 9))',
      javascript: 'function twoSum(nums, target) {\n  // Write your O(n) solution here\n  const map = new Map();\n  for (let i = 0; i < nums.length; i++) {\n    const comp = target - nums[i];\n    if (map.has(comp)) return [map.get(comp), i];\n    map.set(nums[i], i);\n  }\n  return [];\n}\nconsole.log(twoSum([2, 7, 11, 15], 9));',
    },
    expectedKeywords: ['hash', 'map', 'dictionary', 'o(n)', 'complement', 'space', 'time', 'lookup'],
    hints: [
      'Instead of checking every pair in O(n^2), think about what value you need to pair with the current element.',
      'Store previously visited numbers and their indices in a Hash Map / dictionary for O(1) average lookup.',
      'For each num, check if (target - num) already exists in the map before inserting num.'
    ],
    followUpPrompt: 'What would the time and space complexity be if the input array were already sorted and you wanted O(1) extra space?'
  },
  {
    id: 'q-sliding-window',
    kind: 'coding',
    topic: 'two pointers & sliding window',
    difficulty: 'medium',
    title: 'Longest Substring Without Repeating Characters',
    prompt:
      'Given a string `s`, find the length of the longest substring without repeating characters. Walk through how your sliding window pointers move.',
    constraints: ['0 <= s.length <= 5 * 10^4'],
    input_format: 's = "abcabcbb"',
    output_format: '3',
    visible_tests: [
      { input: 's = "abcabcbb"', expected_output: '3 ("abc")' },
      { input: 's = "bbbbb"', expected_output: '1 ("b")' },
    ],
    starter_code: {
      python: 'def length_of_longest_substring(s: str) -> int:\n    # Sliding window with last-seen index\n    last = {}\n    left = best = 0\n    for right, ch in enumerate(s):\n        if ch in last and last[ch] >= left:\n            left = last[ch] + 1\n        last[ch] = right\n        best = max(best, right - left + 1)\n    return best\n\nprint(length_of_longest_substring("abcabcbb"))',
      javascript: 'function lengthOfLongestSubstring(s) {\n  const last = new Map();\n  let left = 0, best = 0;\n  for (let right = 0; right < s.length; right++) {\n    if (last.has(s[right]) && last.get(s[right]) >= left) {\n      left = last.get(s[right]) + 1;\n    }\n    last.set(s[right], right);\n    best = Math.max(best, right - left + 1);\n  }\n  return best;\n}\nconsole.log(lengthOfLongestSubstring("abcabcbb"));',
    },
    expectedKeywords: ['window', 'pointer', 'left', 'right', 'set', 'map', 'o(n)', 'duplicate'],
    hints: [
      'Maintain a window [left, right] that always contains unique characters.',
      'Use a Set or Hash Map to track characters currently inside the window.',
      'When a duplicate is found at `right`, jump `left` past the previous occurrence.'
    ],
    followUpPrompt: 'How does storing the last-seen index in a map improve over removing characters one-by-one from a Set?'
  },
  {
    id: 'q-valid-parens',
    kind: 'coding',
    topic: 'stacks & queues',
    difficulty: 'easy',
    title: 'Balanced Parentheses & Stack Invariant',
    prompt:
      'Given a string containing `(`, `)`, `{`, `}`, `[`, `]`, determine if the input string is valid. Explain why a Stack is the ideal data structure here.',
    constraints: ['1 <= s.length <= 10^4'],
    input_format: 's = "({[]})"',
    output_format: 'true',
    visible_tests: [
      { input: 's = "({[]})"', expected_output: 'true' },
      { input: 's = "(]"', expected_output: 'false' },
    ],
    starter_code: {
      python: 'def is_valid(s: str) -> bool:\n    pairs = {")": "(", "}": "{", "]": "["}\n    stack = []\n    for ch in s:\n        if ch in pairs:\n            if not stack or stack.pop() != pairs[ch]:\n                return False\n        else:\n            stack.append(ch)\n    return len(stack) == 0\n\nprint(is_valid("({[]})"))',
      javascript: 'function isValid(s) {\n  const pairs = { ")": "(", "}": "{", "]": "[" };\n  const stack = [];\n  for (const ch of s) {\n    if (pairs[ch]) {\n      if (stack.pop() !== pairs[ch]) return false;\n    } else stack.push(ch);\n  }\n  return stack.length === 0;\n}\nconsole.log(isValid("({[]})"));',
    },
    expectedKeywords: ['stack', 'lifo', 'push', 'pop', 'empty', 'o(n)', 'matching', 'bracket'],
    hints: [
      'The most recently opened bracket must be closed first (LIFO order).',
      'Push opening brackets onto a stack; on a closing bracket, check if the stack top matches.',
      'At the end, the stack must be completely empty.'
    ],
    followUpPrompt: 'What edge cases would you test (e.g. odd length, starts with closing bracket, unclosed opening brackets)?'
  },
  {
    id: 'q-react-hooks',
    kind: 'coding',
    topic: 'React (components, props/state, hooks, effects, rendering)',
    difficulty: 'medium',
    title: 'React Rendering, Hooks & Stale Closures',
    prompt:
      'Explain how React decides when to re-render a component, and how `useEffect` dependency arrays prevent stale closures or infinite loops.',
    constraints: ['Focus on React 18+ rendering, keys, memoization, and effect cleanup.'],
    input_format: 'Conceptual + Counter/Fetch hook example',
    output_format: 'Clear verbal/written explanation + clean code',
    visible_tests: [
      { input: 'Explain state batching & cleanup', expected_output: 'Covers deps, cleanup, keys' }
    ],
    starter_code: {
      javascript: 'function useDebouncedValue(value, delay = 300) {\n  // Explain how cleanup prevents stale timers\n  // const [debounced, setDebounced] = useState(value);\n  return value;\n}\nconsole.log(useDebouncedValue("react", 300));',
      python: '# Conceptual Web Question — Explain in the voice/chat box or write pseudocode\nprint("Ready")',
    },
    expectedKeywords: ['state', 'props', 'dependency', 'cleanup', 'closure', 'reconcil', 'memo', 'render'],
    hints: [
      'Think about what triggers a re-render: state updates, parent re-renders, or context changes.',
      'If a value used inside `useEffect` is omitted from the dependency array, the effect captures an old value (stale closure).',
      'Returning a cleanup function cancels timers, subscriptions, or AbortControllers before the next effect runs.'
    ],
    followUpPrompt: 'When would you reach for `useMemo` or `useCallback`, and when can overusing them actually hurt?'
  },
  {
    id: 'q-js-async',
    kind: 'coding',
    topic: 'JavaScript (closures, scope, async/promises, DOM, ES6+)',
    difficulty: 'medium',
    title: 'JavaScript Event Loop, Promises & Closures',
    prompt:
      'Explain the difference between the Microtask Queue and Macrotask Queue in the JavaScript Event Loop, and how `async/await` is built on Promises.',
    constraints: ['Cover call stack, microtasks, setTimeout, and error handling.'],
    input_format: 'Promise.resolve().then(...) vs setTimeout(..., 0)',
    output_format: 'Execution order explanation',
    visible_tests: [
      { input: 'sync -> microtask -> macrotask', expected_output: 'Microtasks drain before next macrotask' }
    ],
    starter_code: {
      javascript: 'console.log("1: sync");\nsetTimeout(() => console.log("2: macrotask"), 0);\nPromise.resolve().then(() => console.log("3: microtask"));\nconsole.log("4: sync");',
      python: 'print("Use JavaScript tab to run Event Loop demo")',
    },
    expectedKeywords: ['call stack', 'microtask', 'macrotask', 'promise', 'event loop', 'async', 'await', 'closure'],
    hints: [
      'Synchronous code runs first on the Call Stack.',
      'Promise `.then` callbacks go to the Microtask Queue, while `setTimeout` goes to the Macrotask/Task Queue.',
      'The Event Loop drains the entire Microtask Queue before picking up the next Macrotask.'
    ],
    followUpPrompt: 'How do closures work with `let` vs `var` inside a `for` loop with `setTimeout`?'
  },
  {
    id: 'q-node-rest',
    kind: 'coding',
    topic: 'Express (routing, middleware, REST design, JWT auth, error handling)',
    difficulty: 'medium',
    title: 'REST API Design, Middleware & Auth Security',
    prompt:
      'How do you structure Express middleware for JWT authentication, input validation, and centralized error handling without leaking stack traces?',
    constraints: ['Cover HTTP status codes (401 vs 403), idempotency, and rate limiting.'],
    input_format: 'API Request -> Auth Middleware -> Controller -> Error Handler',
    output_format: 'Architecture explanation',
    visible_tests: [
      { input: '401 Unauthorized vs 403 Forbidden', expected_output: 'Identity missing vs permission denied' }
    ],
    starter_code: {
      javascript: 'function authMiddleware(req, res, next) {\n  // Check Bearer token, attach req.user, call next()\n  console.log("Middleware pattern ready");\n}\nauthMiddleware();',
      python: 'print("REST API architecture ready")',
    },
    expectedKeywords: ['middleware', 'jwt', '401', '403', 'next', 'validation', 'status', 'token', 'rate'],
    hints: [
      '401 means unauthenticated (missing/invalid token); 403 means authenticated but lacking permission.',
      'Express error-handling middleware takes 4 arguments: `(err, req, res, next)`.',
      'Always validate request bodies at the boundary (e.g., Zod/Joi) before hitting database logic.'
    ],
    followUpPrompt: 'How would you handle token refresh securely using httpOnly cookies vs localStorage?'
  }
];

export function selectQuestionsForSession(config?: {
  domain?: string;
  topics?: string[];
  question_budget?: number;
}): SimQuestion[] {
  const domain = (config?.domain || 'dsa').toLowerCase();
  const topics = (config?.topics || []).map((t) => t.toLowerCase());
  const budget = Math.min(6, Math.max(3, config?.question_budget || 4));

  // Prioritize questions matching domain & selected topics, rotating order by timestamp
  const domainPool = QUESTION_BANK.filter((q) => {
    const isWeb = ['react', 'javascript', 'express', 'node', 'html', 'css', 'mongodb', 'http'].some((k) =>
      q.topic.toLowerCase().includes(k)
    );
    return domain === 'web' ? isWeb : !isWeb;
  });

  const secondaryPool = QUESTION_BANK.filter((q) => !domainPool.includes(q));
  const ordered = [
    ...domainPool.sort((a, b) => {
      const aMatch = topics.some((t) => a.topic.toLowerCase().includes(t) || t.includes(a.topic.toLowerCase())) ? 0 : 1;
      const bMatch = topics.some((t) => b.topic.toLowerCase().includes(t) || t.includes(b.topic.toLowerCase())) ? 0 : 1;
      return aMatch - bMatch;
    }),
    ...secondaryPool,
  ];

  // Rotate slightly so repeated sessions don't always start identically
  const shift = Math.floor(Date.now() / 1000) % Math.max(1, domainPool.length);
  const rotatedDomain = [
    ...ordered.slice(shift, domainPool.length),
    ...ordered.slice(0, shift),
    ...ordered.slice(domainPool.length),
  ];

  return rotatedDomain.slice(0, budget);
}

export function evaluateAnswerTurn(
  question: SimQuestion,
  answerText: string,
  currentRecord: QuestionEvalRecord,
  isFollowUpTurn: boolean
): {
  reply: string;
  advanceToNext: boolean;
  updatedRecord: QuestionEvalRecord;
} {
  const lower = answerText.toLowerCase();
  const words = answerText.trim().split(/\s+/).filter(Boolean);
  const newMatched = question.expectedKeywords.filter(
    (kw) => lower.includes(kw.toLowerCase()) && !currentRecord.matchedKeywords.includes(kw)
  );
  const allMatched = [...currentRecord.matchedKeywords, ...newMatched];
  const answers = [...currentRecord.answers, answerText];

  // Compute dynamic score out of 10
  const keywordRatio = allMatched.length / Math.max(1, question.expectedKeywords.length);
  const depthBonus = words.length >= 25 ? 2.2 : words.length >= 12 ? 1.4 : words.length >= 5 ? 0.7 : 0.2;
  const codeBonus = currentRecord.codeSubmitted && currentRecord.testsPassed > 0 ? 2.0 : 0;
  const hintPenalty = currentRecord.hintsUsed * 0.6;
  const rawScore = Math.min(10, Math.max(2, 3.0 + keywordRatio * 4.8 + depthBonus + codeBonus - hintPenalty));

  const updatedRecord: QuestionEvalRecord = {
    ...currentRecord,
    answers,
    matchedKeywords: allMatched,
    score10: Math.round(rawScore * 10) / 10,
  };

  if (!isFollowUpTurn && words.length < 18 && allMatched.length < 3) {
    return {
      reply: `Thanks for starting with that. ${question.followUpPrompt} Could you elaborate a bit more on the complexity or trade-offs?`,
      advanceToNext: false,
      updatedRecord,
    };
  }

  const praise =
    allMatched.length >= 3
      ? `Great explanation — you covered key concepts like ${allMatched.slice(0, 3).join(', ')}.`
      : words.length >= 12
      ? `Good effort walking through your thought process.`
      : `Noted.`;

  return {
    reply: `${praise} Let's move forward.`,
    advanceToNext: true,
    updatedRecord,
  };
}

export function buildAndSaveScorecard(
  sessionId: string,
  mode: string,
  config: any,
  records: QuestionEvalRecord[],
  turns: Array<{ speaker: string; text: string; timestamp: string }>
): ScorecardData {
  const db = getMockDB();
  const student = db.currentUser || db.users[0];

  const evaluated = records.filter((r) => !r.skipped && (r.answers.length > 0 || r.codeSubmitted));
  const avg10 =
    records.length > 0
      ? records.reduce((sum, r) => sum + (r.skipped ? 1.5 : r.answers.length > 0 || r.codeSubmitted ? r.score10 : 2.0), 0) /
        records.length
      : 4.0;

  const overall10 = Math.round(avg10 * 10) / 10;
  const overall100 = Math.round(overall10 * 10);

  const totalAnswers = records.reduce((s, r) => s + r.answers.length, 0);
  const totalKeywords = records.reduce((s, r) => s + r.matchedKeywords.length, 0);
  const totalHints = records.reduce((s, r) => s + r.hintsUsed, 0);
  const codeSubs = records.filter((r) => r.codeSubmitted).length;

  const problemSolving = Math.min(10, Math.max(2, Math.round((overall10 + (codeSubs > 0 ? 0.5 : -0.3)) * 10) / 10));
  const technicalAccuracy = Math.min(10, Math.max(2, Math.round((3.5 + Math.min(6.5, totalKeywords * 0.7)) * 10) / 10));
  const communication = Math.min(10, Math.max(2, Math.round((3.5 + Math.min(6.5, totalAnswers * 1.4)) * 10) / 10));
  const codeQuality = Math.min(10, Math.max(2, Math.round((codeSubs > 0 ? overall10 : Math.max(3, overall10 - 1)) * 10) / 10));
  const complexity = Math.min(10, Math.max(2, Math.round((overall10 - totalHints * 0.3) * 10) / 10));

  const recommendation =
    overall10 >= 8.2
      ? 'Strong'
      : overall10 >= 6.5
      ? 'Good'
      : overall10 >= 4.8
      ? 'Borderline'
      : 'Needs Improvement';

  const breakdown: QuestionBreakdownItem[] = records.map((r, idx) => ({
    question_id: r.question.id,
    idx: idx + 1,
    topic: r.question.topic,
    kind: r.question.kind,
    difficulty: r.question.difficulty,
    prompt: r.question.prompt,
    hints_used: r.hintsUsed,
    clarifications_used: 0,
    tests_passed: r.codeSubmitted ? r.testsPassed : null,
    tests_total: r.codeSubmitted ? r.testsTotal : null,
    outcome: r.skipped ? 'Failed' : r.score10 >= 7 ? 'Passed' : 'Partial',
    complexity_notes: `Earned ${r.score10}/10 • Keywords matched: ${r.matchedKeywords.join(', ') || 'none'}`,
  }));

  const strengths = [];
  if (totalKeywords >= 3) strengths.push(`Strong technical vocabulary across ${records.map((r) => r.question.topic).slice(0, 2).join(' & ')}`);
  if (totalAnswers >= records.length) strengths.push('Engaged consistently with detailed spoken/written explanations');
  if (codeSubs > 0) strengths.push('Executed and submitted working code in the live editor');
  if (strengths.length === 0) strengths.push('Completed the simulated interview flow');

  const improvementAreas = [];
  if (totalKeywords < 4) improvementAreas.push('Include explicit Big-O time & space complexity and data-structure trade-offs in your explanations');
  if (codeSubs === 0) improvementAreas.push('Run and submit code solutions in the editor alongside verbal explanations');
  if (totalHints > 1) improvementAreas.push('Practice solving medium problems independently before requesting hints');
  if (evaluated.length < records.length) improvementAreas.push('Attempt all questions rather than skipping to maximize overall score');

  const scorecard: ScorecardData = {
    id: `sc-${Date.now()}`,
    session_id: sessionId,
    mode,
    domain: config?.domain || 'dsa',
    template_title: `${(config?.domain || 'dsa').toUpperCase()} AI Technical Interview`,
    started_at: new Date(Date.now() - 600000).toISOString(),
    ended_at: new Date().toISOString(),
    generated_at: new Date().toISOString(),
    student: {
      id: student?.id,
      name: student?.name || 'Candidate',
      usn: student?.usn,
      department: student?.department || 'Computer Science',
      year: student?.year || 4,
    },
    config,
    overall_score: overall10,
    overall_recommendation: recommendation,
    scores: {
      overall: overall10,
      problem_solving: problemSolving,
      technical_accuracy: technicalAccuracy,
      communication,
      code_quality: codeQuality,
      complexity,
    },
    summary: {
      strengths,
      improvement_areas: improvementAreas,
      study_suggestions: records.map((r) => `Review ${r.question.topic}: ${r.question.hints[0]}`),
      verified_evidence: [`Evaluated ${evaluated.length}/${records.length} questions • ${totalKeywords} key concepts verified`],
      per_question_breakdown: breakdown,
      languages_detected: { EN: totalAnswers || 1 },
      evaluation_status: 'complete',
    },
    turns: turns.map((t, i) => ({
      idx: i + 1,
      speaker: t.speaker === 'candidate' ? 'candidate' : 'interviewer',
      text: t.text,
      created_at: t.timestamp,
    })),
  };

  // Persist into MockDB so StudentDashboard & StudentScorecardsPage update immediately
  const listEntry = {
    ...scorecard,
    title: scorecard.template_title,
    interview_title: scorecard.template_title,
    type: mode,
    date: new Date().toLocaleDateString(),
    created_at: scorecard.generated_at,
    score: overall100,
    overall_score: overall10,
    duration: '12 mins',
    status: 'completed',
    metrics: {
      problem_solving: Math.round(problemSolving * 10),
      communication: Math.round(communication * 10),
      technical_accuracy: Math.round(technicalAccuracy * 10),
      code_quality: Math.round(codeQuality * 10),
    },
    feedback: `${recommendation} (${overall10}/10). ${strengths[0]}. ${improvementAreas[0] || ''}`,
  };

  db.scorecards = [listEntry, ...(db.scorecards || []).filter((s: any) => s.session_id !== sessionId)];
  saveMockDB(db);

  return scorecard;
}
