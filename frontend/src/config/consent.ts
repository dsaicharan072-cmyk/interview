/**
 * Student Pre-Interview Consent Disclosure Configuration
 * Defined in SPEC.md §16 (Security and Privacy).
 * 
 * Edit this file to update the disclosure terms presented to candidates before taking interviews.
 */

export interface ConsentConfig {
  title: string;
  version: string;
  lastUpdated: string;
  mainDisclosure: string;
  privacyHighlights: Array<{
    title: string;
    description: string;
  }>;
  checkboxLabel: string;
  agreeButtonText: string;
}

export const consentConfig: ConsentConfig = {
  title: 'AI Processing & Data Privacy Disclosure',
  version: '1.0.0',
  lastUpdated: 'October 2026',
  mainDisclosure:
    'Transcripts and short audio clips are processed by third-party free-tier providers (Google, Groq, etc.), and free tiers may use submitted content to improve their products under their terms; the college should review this before rollout.',
  privacyHighlights: [
    {
      title: 'Zero Audio Storage Policy',
      description:
        'Raw audio speech buffers are processed in transient memory for transcription and immediately discarded. No audio recordings are permanently stored on servers.',
    },
    {
      title: 'Evaluation Data',
      description:
        'Speech transcripts, code submissions, and rubric scorecards are retained for your college mentors to review your progress and offer personalized feedback.',
    },
    {
      title: 'Proctoring & Integrity',
      description:
        'For official published assessments, window focus and paste telemetry are recorded to ensure fairness. Practice mode sessions never record integrity events.',
    },
  ],
  checkboxLabel:
    'I have read and agree to the interview data disclosure and third-party AI processing terms.',
  agreeButtonText: 'I Understand & Agree',
};
