import React, { useState } from 'react';
import { ShieldCheck, AlertCircle, X, Check } from 'lucide-react';
import { consentConfig } from '../../config/consent';

interface ConsentModalProps {
  isOpen: boolean;
  onAgree: () => void;
  onCancel: () => void;
}

export const ConsentModal: React.FC<ConsentModalProps> = ({
  isOpen,
  onAgree,
  onCancel,
}) => {
  const [hasAgreed, setHasAgreed] = useState(false);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
      <div className="w-full max-w-xl overflow-hidden rounded-3xl border border-sky-100 bg-white shadow-2xl animate-fade-in">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-sky-100 bg-gradient-to-r from-sky-50 via-white to-blue-50 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-sky-600">
                Candidate Privacy Terms
              </span>
              <h3 className="text-base font-bold text-slate-800">{consentConfig.title}</h3>
            </div>
          </div>
          <button
            onClick={onCancel}
            aria-label="Close modal"
            className="rounded-xl p-1.5 text-slate-400 transition hover:bg-sky-50 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <div className="max-h-[65vh] overflow-y-auto p-6 space-y-4 text-xs text-slate-600">
          {/* Main Mandatory Disclosure from SPEC §16 */}
          <div className="rounded-2xl border border-sky-200 bg-sky-50/80 p-4 text-sky-950">
            <div className="flex items-start gap-2.5">
              <AlertCircle className="h-5 w-5 shrink-0 text-sky-600 mt-0.5" />
              <div>
                <p className="font-bold text-sky-950 mb-1">Third-Party AI Processing Notice:</p>
                <p className="text-[11px] leading-relaxed text-sky-900">
                  {consentConfig.mainDisclosure}
                </p>
              </div>
            </div>
          </div>

          {/* Privacy Highlights */}
          <div className="space-y-3">
            <h4 className="font-bold text-slate-800 text-xs uppercase tracking-wider text-sky-700">
              Platform Privacy Guarantees
            </h4>
            <div className="grid gap-2.5">
              {consentConfig.privacyHighlights.map((item, idx) => (
                <div
                  key={idx}
                  className="rounded-2xl border border-sky-100 bg-sky-50/30 p-3.5 shadow-sm"
                >
                  <p className="font-bold text-slate-800 mb-0.5">{item.title}</p>
                  <p className="text-[11px] text-slate-500 leading-relaxed">
                    {item.description}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Agreement Checkbox */}
          <div className="pt-2">
            <label className="flex items-start gap-3 cursor-pointer rounded-2xl border border-sky-200 bg-sky-50/50 p-3.5 transition hover:border-sky-300">
              <input
                type="checkbox"
                checked={hasAgreed}
                onChange={(e) => setHasAgreed(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded border-slate-300 text-sky-600 focus:ring-sky-500"
              />
              <span className="text-xs text-slate-700 font-medium select-none">
                {consentConfig.checkboxLabel}
              </span>
            </label>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-sky-100 bg-gradient-to-r from-sky-50/50 via-white to-blue-50/50 px-6 py-4">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600 shadow-sm hover:bg-slate-50 hover:text-slate-800"
          >
            Cancel
          </button>

          <button
            type="button"
            onClick={onAgree}
            disabled={!hasAgreed}
            className="flex items-center gap-2 rounded-xl bg-sky-600 px-5 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-40 disabled:cursor-not-allowed hover:scale-[1.01]"
          >
            <Check className="h-4 w-4" />
            {consentConfig.agreeButtonText}
          </button>
        </div>
      </div>
    </div>
  );
};
