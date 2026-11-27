import React, { useMemo } from 'react';
import { CheckCircle2, XCircle, Globe, Terminal } from 'lucide-react';

export interface WebTaskPreviewProps {
  kind: string;
  code: string;
  runResult?: any;
  submitResult?: any;
}

export const WebTaskPreview: React.FC<WebTaskPreviewProps> = ({
  kind,
  code,
  runResult,
  submitResult,
}) => {
  // Construct self-contained iframe document for HTML/CSS tasks
  const iframeSrcDoc = useMemo(() => {
    if (kind !== 'web_html_css' && kind !== 'web_react') {
      return '';
    }

    if (kind === 'web_html_css') {
      return `
        <!DOCTYPE html>
        <html>
          <head>
            <meta charset="utf-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <style>
              body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 16px; color: #0f172a; }
            </style>
          </head>
          <body>
            ${code}
          </body>
        </html>
      `;
    }

    // Lightweight browser React runner for web_react
    return `
      <!DOCTYPE html>
      <html>
        <head>
          <meta charset="utf-8" />
          <script src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
          <script src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
          <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
          <style>
            body { font-family: sans-serif; margin: 0; padding: 16px; color: #0f172a; }
          </style>
        </head>
        <body>
          <div id="root"></div>
          <script type="text/babel">
            try {
              ${code}
              if (typeof App !== 'undefined') {
                ReactDOM.render(<App />, document.getElementById('root'));
              } else if (typeof Component !== 'undefined') {
                ReactDOM.render(<Component />, document.getElementById('root'));
              }
            } catch (err) {
              document.getElementById('root').innerHTML = '<div style="color: red; font-family: monospace;">React Render Error: ' + err.message + '</div>';
            }
          </script>
        </body>
      </html>
    `;
  }, [kind, code]);

  if (kind === 'web_html_css' || kind === 'web_react') {
    return (
      <div className="flex h-full flex-col rounded-2xl border border-sky-100 bg-white overflow-hidden shadow-sm">
        {/* Header bar */}
        <div className="flex h-11 items-center justify-between border-b border-sky-100 bg-gradient-to-r from-sky-50 via-white to-blue-50 px-4">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-800">
            <Globe className="h-4 w-4 text-sky-600" />
            <span>Interactive Web Preview ({kind === 'web_react' ? 'React Component' : 'HTML/CSS/JS'})</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="flex h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-[10px] uppercase font-bold text-sky-700">Sandboxed IFrame</span>
          </div>
        </div>

        {/* Live Preview Iframe */}
        <div className="flex-1 bg-white relative">
          <iframe
            title="Web Task Preview"
            srcDoc={iframeSrcDoc}
            sandbox="allow-scripts allow-modals"
            className="w-full h-full border-none"
          />
        </div>
      </div>
    );
  }

  // Node/Express or Mongo backend task preview
  return (
    <div className="flex h-full flex-col rounded-2xl border border-sky-100 bg-white p-5 space-y-4 font-mono text-xs overflow-y-auto shadow-sm">
      <div className="flex items-center justify-between border-b border-sky-100 pb-3">
        <div className="flex items-center gap-2 text-slate-800 font-bold">
          <Terminal className="h-4 w-4 text-sky-600" />
          <span>Server Execution Sandbox ({kind.replace('web_', '').toUpperCase()})</span>
        </div>
        <span className="rounded-full bg-sky-100 border border-sky-200 px-3 py-0.5 text-[10px] font-bold text-sky-800">
          In-Process HTTP Injection
        </span>
      </div>

      <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-4 space-y-2 text-slate-700">
        <div className="text-[10px] uppercase font-bold text-sky-700">Service Contract:</div>
        <p className="text-slate-600 leading-relaxed font-sans text-xs">
          Your exported module is tested with synthetic in-process request injection (e.g. GET /api/profile with Bearer auth).
        </p>
      </div>

      {runResult && (
        <div className="space-y-2">
          <div className="text-[10px] uppercase font-bold text-slate-500">Execution Output:</div>
          <pre className="rounded-2xl bg-slate-50 border border-slate-200 p-3.5 text-[11px] text-slate-800 whitespace-pre-wrap overflow-x-auto">
            {runResult.stdout || 'Endpoint executed with status 200 OK'}
          </pre>
        </div>
      )}

      {submitResult && (
        <div className="rounded-2xl border border-sky-100 bg-sky-50/40 p-4 flex items-center justify-between shadow-xs">
          <div className="flex items-center gap-2">
            {submitResult.passed ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            ) : (
              <XCircle className="h-4 w-4 text-rose-500" />
            )}
            <span className="text-slate-800 font-semibold">
              Contract Validation: {submitResult.tests_passed}/{submitResult.tests_total} checks passed
            </span>
          </div>
          <span
            className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
              submitResult.passed ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-rose-50 text-rose-700 border border-rose-200'
            }`}
          >
            {submitResult.passed ? 'Passed' : 'Partial'}
          </span>
        </div>
      )}
    </div>
  );
};
