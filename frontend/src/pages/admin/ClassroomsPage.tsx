import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  GraduationCap,
  Plus,
  Upload,
  AlertCircle,
  CheckCircle,
  FileText,
  Download,
  X,
  RefreshCw,
  Eye,
  KeyRound,
  ShieldCheck,
} from 'lucide-react';

interface FacultySlot {
  id: string;
  slot: number;
  faculty_id: string;
  faculty_name: string;
  faculty_email: string;
}

interface Classroom {
  id: string;
  name: string;
  year: number;
  section?: string;
  capacity: number;
  enrolled_count: number;
  faculty_slots: FacultySlot[];
  created_at: string;
}

interface ApprovedFaculty {
  id: string;
  name: string;
  email: string;
  department?: string;
}

interface ActivationCodeItem {
  usn: string;
  name: string;
  activation_code: string;
}

interface CSVUploadResult {
  total_rows: number;
  imported_count: number;
  over_capacity: boolean;
  errors: string[];
  codes: ActivationCodeItem[];
}

interface StudentItem {
  id: string;
  name: string;
  usn: string;
  status: string;
  year?: number;
  photo_path?: string;
}

export const ClassroomsPage: React.FC = () => {
  const [classrooms, setClassrooms] = useState<Classroom[]>([]);
  const [approvedFaculty, setApprovedFaculty] = useState<ApprovedFaculty[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );

  // Create Modal
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState({ name: '', year: 1, section: 'A', capacity: 60 });
  const [isSubmittingCreate, setIsSubmittingCreate] = useState(false);

  // Assign Faculty Modal
  const [assignClassroom, setAssignClassroom] = useState<Classroom | null>(null);
  const [assignSlot, setAssignSlot] = useState<1 | 2>(1);
  const [selectedFacultyId, setSelectedFacultyId] = useState<string>('');
  const [isAssigning, setIsAssigning] = useState(false);

  // Upload CSV Modal
  const [uploadClassroom, setUploadClassroom] = useState<Classroom | null>(null);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<CSVUploadResult | null>(null);
  const [uploadErrors, setUploadErrors] = useState<string[]>([]);

  // Students Observation Modal
  const [observeClassroom, setObserveClassroom] = useState<Classroom | null>(null);
  const [classroomStudents, setClassroomStudents] = useState<StudentItem[]>([]);
  const [isLoadingStudents, setIsLoadingStudents] = useState(false);
  const [reissuedCode, setReissuedCode] = useState<{ usn: string; code: string } | null>(null);

  const fetchData = async () => {
    setIsLoading(true);
    setFeedback(null);
    try {
      const [classroomsData, facultyData] = await Promise.all([
        apiRequest<Classroom[]>('/admin/classrooms'),
        apiRequest<ApprovedFaculty[]>('/admin/faculty/approved').catch(() => []),
      ]);
      setClassrooms(classroomsData);
      setApprovedFaculty(facultyData);
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to load classrooms.' });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmittingCreate(true);
    setFeedback(null);
    try {
      await apiRequest<Classroom>('/admin/classrooms', {
        method: 'POST',
        body: JSON.stringify({
          name: createForm.name.trim(),
          year: Number(createForm.year),
          section: createForm.section.trim() || undefined,
          capacity: Number(createForm.capacity),
        }),
      });
      setIsCreateOpen(false);
      setCreateForm({ name: '', year: 1, section: 'A', capacity: 60 });
      setFeedback({ type: 'success', message: 'Classroom cohort created successfully!' });
      await fetchData();
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to create classroom.' });
    } finally {
      setIsSubmittingCreate(false);
    }
  };

  const handleAssignSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignClassroom || !selectedFacultyId) return;
    setIsAssigning(true);
    setFeedback(null);
    try {
      await apiRequest(`/admin/classrooms/${assignClassroom.id}/assign-faculty`, {
        method: 'POST',
        body: JSON.stringify({
          slot: assignSlot,
          faculty_id: selectedFacultyId,
        }),
      });
      setAssignClassroom(null);
      setFeedback({
        type: 'success',
        message: `Assigned faculty to Slot ${assignSlot} in ${assignClassroom.name}.`,
      });
      await fetchData();
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to assign faculty slot.' });
    } finally {
      setIsAssigning(false);
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadClassroom || !csvFile) return;
    setIsUploading(true);
    setUploadResult(null);
    setUploadErrors([]);
    try {
      const formData = new FormData();
      formData.append('file', csvFile);

      const result = await apiRequest<CSVUploadResult>(
        `/admin/classrooms/${uploadClassroom.id}/students/upload`,
        {
          method: 'POST',
          body: formData,
        }
      );
      setUploadResult(result);
      await fetchData();
    } catch (err: any) {
      if (err?.detail?.over_capacity) {
        setUploadErrors(['Classroom capacity exceeded. Import aborted to preserve exact limits.']);
      } else if (err?.detail?.errors && Array.isArray(err.detail.errors) && err.detail.errors.length > 0) {
        setUploadErrors(err.detail.errors);
      } else {
        setUploadErrors([err?.message || 'Failed to upload student CSV.']);
      }
    } finally {
      setIsUploading(false);
    }
  };

  const downloadCodesCSV = () => {
    if (!uploadResult || !uploadResult.codes.length) return;
    const header = 'usn,name,activation_code\n';
    const rows = uploadResult.codes.map((c) => `"${c.usn}","${c.name}","${c.activation_code}"`).join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `activation_codes_${uploadClassroom?.name || 'classroom'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const openObserveStudents = async (c: Classroom) => {
    setObserveClassroom(c);
    setIsLoadingStudents(true);
    setReissuedCode(null);
    try {
      const data = await apiRequest<StudentItem[]>(`/admin/observation/classrooms/${c.id}/students`);
      setClassroomStudents(data);
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to load students.' });
    } finally {
      setIsLoadingStudents(false);
    }
  };

  const handleReissueCode = async (studentId: string, usn: string) => {
    try {
      const res = await apiRequest<{ new_activation_code: string }>(
        `/admin/students/${studentId}/reissue-code`,
        { method: 'POST' }
      );
      setReissuedCode({ usn, code: res.new_activation_code });
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to reissue code.' });
    }
  };

  return (
    <div className="space-y-6 text-slate-800">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Classrooms & Rosters</h1>
          <p className="mt-1 text-sm text-slate-500">
            Define classroom cohorts, assign faculty slots (max 2), and ingest student rosters via CSV.
          </p>
        </div>

        <button
          onClick={() => setIsCreateOpen(true)}
          className="flex items-center gap-2 rounded-xl bg-sky-600 px-4 py-2.5 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500"
        >
          <Plus className="h-4 w-4" />
          Create Classroom
        </button>
      </div>

      {feedback && (
        <div
          className={`flex items-center gap-2 rounded-xl border p-4 text-sm ${
            feedback.type === 'success'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle className="h-4 w-4 shrink-0 text-emerald-500" />
          ) : (
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
          )}
          <span>{feedback.message}</span>
        </div>
      )}

      {/* Classroom Cards Grid */}
      {isLoading ? (
        <div className="flex h-64 items-center justify-center rounded-2xl border border-sky-100 bg-white shadow-sm">
          <div className="flex items-center gap-3 text-slate-500">
            <RefreshCw className="h-5 w-5 animate-spin text-sky-600" />
            <span className="text-sm">Loading classroom rosters...</span>
          </div>
        </div>
      ) : classrooms.length === 0 ? (
        <div className="flex h-64 flex-col items-center justify-center rounded-2xl border border-dashed border-sky-200 bg-sky-50/30 p-8 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-sky-700 border border-sky-200">
            <GraduationCap className="h-6 w-6" />
          </div>
          <h3 className="mt-3 text-sm font-semibold text-slate-900">No Classrooms Created</h3>
          <p className="mt-1 text-xs text-slate-500">
            Click "Create Classroom" above to setup your first student cohort.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {classrooms.map((c) => {
            const slot1 = c.faculty_slots.find((s) => s.slot === 1);
            const slot2 = c.faculty_slots.find((s) => s.slot === 2);
            const percentFilled = Math.min(100, Math.round((c.enrolled_count / c.capacity) * 100));
            const isFull = c.enrolled_count >= c.capacity;

            return (
              <div
                key={c.id}
                className="flex flex-col justify-between rounded-2xl border border-sky-100 bg-white p-6 shadow-sm transition hover:border-sky-300 hover:shadow-md"
              >
                <div>
                  <div className="flex items-start justify-between">
                    <div>
                      <h2 className="text-lg font-bold text-slate-900">{c.name}</h2>
                      <p className="mt-0.5 text-xs text-slate-500">
                        Year {c.year} {c.section ? `• Section ${c.section}` : ''}
                      </p>
                    </div>

                    <span
                      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold border ${
                        isFull
                          ? 'border-rose-200 bg-rose-50 text-rose-700'
                          : 'border-emerald-200 bg-emerald-50 text-emerald-700'
                      }`}
                    >
                      {c.enrolled_count} / {c.capacity} Enrolled
                    </span>
                  </div>

                  {/* Capacity Bar */}
                  <div className="mt-4">
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full transition-all duration-500 ${
                          percentFilled > 90
                            ? 'bg-rose-500'
                            : percentFilled > 70
                            ? 'bg-amber-500'
                            : 'bg-sky-600'
                        }`}
                        style={{ width: `${percentFilled}%` }}
                      />
                    </div>
                  </div>

                  {/* Faculty Assignment Slots (Slot 1 & Slot 2) */}
                  <div className="mt-6 space-y-2.5">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Assigned Faculty (Max 2)
                    </span>

                    {/* Slot 1 */}
                    <div className="flex items-center justify-between rounded-xl border border-sky-100 bg-sky-50/40 p-3">
                      <div className="flex items-center gap-2.5">
                        <span className="rounded bg-sky-100 px-1.5 py-0.5 text-[11px] font-bold text-sky-800 border border-sky-200">
                          Slot 1
                        </span>
                        <div>
                          <p className="text-xs font-semibold text-slate-800">
                            {slot1 ? slot1.faculty_name : 'Unassigned'}
                          </p>
                          {slot1 && <p className="text-[11px] text-slate-500">{slot1.faculty_email}</p>}
                        </div>
                      </div>
                      <button
                        onClick={() => {
                          setAssignClassroom(c);
                          setAssignSlot(1);
                          setSelectedFacultyId(slot1?.faculty_id || '');
                        }}
                        className="rounded-lg border border-sky-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-sky-700 transition hover:bg-sky-50"
                      >
                        {slot1 ? 'Change' : 'Assign'}
                      </button>
                    </div>

                    {/* Slot 2 */}
                    <div className="flex items-center justify-between rounded-xl border border-sky-100 bg-sky-50/40 p-3">
                      <div className="flex items-center gap-2.5">
                        <span className="rounded bg-sky-100 px-1.5 py-0.5 text-[11px] font-bold text-sky-800 border border-sky-200">
                          Slot 2
                        </span>
                        <div>
                          <p className="text-xs font-semibold text-slate-800">
                            {slot2 ? slot2.faculty_name : 'Unassigned'}
                          </p>
                          {slot2 && <p className="text-[11px] text-slate-500">{slot2.faculty_email}</p>}
                        </div>
                      </div>
                      <button
                        onClick={() => {
                          setAssignClassroom(c);
                          setAssignSlot(2);
                          setSelectedFacultyId(slot2?.faculty_id || '');
                        }}
                        className="rounded-lg border border-sky-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-sky-700 transition hover:bg-sky-50"
                      >
                        {slot2 ? 'Change' : 'Assign'}
                      </button>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="mt-6 flex items-center gap-3 border-t border-sky-100 pt-4">
                  <button
                    onClick={() => {
                      setUploadClassroom(c);
                      setCsvFile(null);
                      setUploadResult(null);
                      setUploadErrors([]);
                    }}
                    className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-sky-50 border border-sky-200 px-3.5 py-2 text-xs font-semibold text-sky-800 transition hover:bg-sky-100"
                  >
                    <Upload className="h-3.5 w-3.5 text-sky-600" />
                    Upload CSV
                  </button>

                  <button
                    onClick={() => openObserveStudents(c)}
                    className="flex flex-1 items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Roster ({c.enrolled_count})
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* CREATE CLASSROOM MODAL */}
      {isCreateOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-3xl border border-sky-100 bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">Create Classroom</h2>
              <button
                onClick={() => setIsCreateOpen(false)}
                className="text-slate-400 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleCreateSubmit} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Classroom / Batch Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. CSE-A-2026"
                  value={createForm.name}
                  onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })}
                  className="mt-1 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Academic Year (1-4)</label>
                  <select
                    value={createForm.year}
                    onChange={(e) => setCreateForm({ ...createForm, year: Number(e.target.value) })}
                    className="mt-1 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                  >
                    <option value={1}>Year 1</option>
                    <option value={2}>Year 2</option>
                    <option value={3}>Year 3</option>
                    <option value={4}>Year 4</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700">Section</label>
                  <input
                    type="text"
                    placeholder="e.g. A"
                    value={createForm.section}
                    onChange={(e) => setCreateForm({ ...createForm, section: e.target.value })}
                    className="mt-1 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Strict Capacity Limit
                </label>
                <input
                  type="number"
                  min="1"
                  max="500"
                  required
                  value={createForm.capacity}
                  onChange={(e) => setCreateForm({ ...createForm, capacity: Number(e.target.value) })}
                  className="mt-1 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                />
                <p className="mt-1 text-[11px] text-slate-500">
                  Student CSV uploads will strictly abort if the total rows exceed this limit.
                </p>
              </div>

              <div className="mt-6 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setIsCreateOpen(false)}
                  className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmittingCreate}
                  className="rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-50"
                >
                  {isSubmittingCreate ? 'Creating...' : 'Create Classroom'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ASSIGN FACULTY MODAL */}
      {assignClassroom && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-3xl border border-sky-100 bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Assign Faculty Slot</h2>
                <p className="text-xs text-slate-500">{assignClassroom.name}</p>
              </div>
              <button
                onClick={() => setAssignClassroom(null)}
                className="text-slate-400 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleAssignSubmit} className="mt-5 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Select Slot</label>
                <div className="mt-1 flex gap-3">
                  <button
                    type="button"
                    onClick={() => setAssignSlot(1)}
                    className={`flex-1 rounded-xl border py-2 text-xs font-bold ${
                      assignSlot === 1
                        ? 'border-sky-500 bg-sky-50 text-sky-800'
                        : 'border-slate-200 bg-white text-slate-600'
                    }`}
                  >
                    Slot 1 (Lead)
                  </button>
                  <button
                    type="button"
                    onClick={() => setAssignSlot(2)}
                    className={`flex-1 rounded-xl border py-2 text-xs font-bold ${
                      assignSlot === 2
                        ? 'border-sky-500 bg-sky-50 text-sky-800'
                        : 'border-slate-200 bg-white text-slate-600'
                    }`}
                  >
                    Slot 2 (Co-Lead)
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Select Approved Faculty Member
                </label>
                <select
                  required
                  value={selectedFacultyId}
                  onChange={(e) => setSelectedFacultyId(e.target.value)}
                  className="mt-1 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                >
                  <option value="">-- Choose faculty --</option>
                  {approvedFaculty.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name} ({f.department || 'General'} - {f.email})
                    </option>
                  ))}
                </select>
                {approvedFaculty.length === 0 && (
                  <p className="mt-1 text-[11px] text-amber-700">
                    No approved faculty available. Approve faculty in the "Faculty Approvals" queue first.
                  </p>
                )}
              </div>

              <div className="mt-6 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setAssignClassroom(null)}
                  className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isAssigning || !selectedFacultyId}
                  className="rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-50"
                >
                  {isAssigning ? 'Assigning...' : 'Confirm Assignment'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* CSV UPLOAD & ACTIVATION CODES MODAL */}
      {uploadClassroom && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-xl rounded-3xl border border-sky-100 bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Upload Student Roster CSV</h2>
                <p className="text-xs text-slate-500">
                  Target Classroom: <span className="text-slate-800 font-semibold">{uploadClassroom.name}</span>
                </p>
              </div>
              <button
                onClick={() => setUploadClassroom(null)}
                className="text-slate-400 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {!uploadResult ? (
              <form onSubmit={handleUploadSubmit} className="mt-5 space-y-4">
                <div className="rounded-xl border border-sky-100 bg-sky-50/50 p-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-sky-800">
                    <FileText className="h-4 w-4 text-sky-600" />
                    CSV Format Requirement
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    Header row is required:{' '}
                    <code className="rounded bg-sky-100 px-1 py-0.5 text-sky-900 font-mono">
                      usn,name,year,section
                    </code>
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">
                    Example: <code className="text-slate-700 font-mono">1MS21CS001,John Doe,3,A</code>
                  </p>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700">Select .csv File</label>
                  <input
                    type="file"
                    accept=".csv"
                    required
                    onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
                    className="mt-1 block w-full text-xs text-slate-500 file:mr-3 file:rounded-xl file:border-0 file:bg-sky-50 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-sky-700 hover:file:bg-sky-100"
                  />
                </div>

                {uploadErrors.length > 0 && (
                  <div className="rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs text-rose-700">
                    <p className="font-semibold">Validation Errors Detected:</p>
                    <ul className="mt-1 list-disc pl-4 space-y-1">
                      {uploadErrors.map((err, idx) => (
                        <li key={idx}>{err}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="mt-6 flex justify-end gap-3">
                  <button
                    type="button"
                    onClick={() => setUploadClassroom(null)}
                    className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={isUploading || !csvFile}
                    className="flex items-center gap-2 rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-50"
                  >
                    {isUploading ? (
                      <>
                        <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                        Validating & Ingesting...
                      </>
                    ) : (
                      <>
                        <Upload className="h-3.5 w-3.5" />
                        Upload & Generate Codes
                      </>
                    )}
                  </button>
                </div>
              </form>
            ) : (
              /* Success & One-Time Codes Display */
              <div className="mt-5 space-y-4">
                <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-800">
                  <div className="flex items-center gap-2 font-semibold">
                    <CheckCircle className="h-4 w-4 text-emerald-600" />
                    Successfully Ingested {uploadResult.imported_count} Students!
                  </div>
                  <p className="mt-1 text-emerald-700">
                    Students can now activate and sign in directly using their USN without requiring activation codes.
                  </p>
                </div>

                <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                  <p className="font-bold uppercase tracking-wider text-amber-900">
                    ⚠️ Critical Security Notice
                  </p>
                  <p className="mt-0.5">
                    These plaintext activation codes are displayed <strong>EXACTLY ONCE</strong> and cannot
                    be retrieved again. Download the CSV below to distribute to your students.
                  </p>
                </div>

                <div className="max-h-48 overflow-y-auto rounded-xl border border-sky-100 bg-sky-50/40 p-3">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-sky-100 text-slate-500">
                        <th className="pb-2">USN</th>
                        <th className="pb-2">Name</th>
                        <th className="pb-2">Code</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-sky-100 font-mono">
                      {uploadResult.codes.map((item) => (
                        <tr key={item.usn} className="text-slate-700">
                          <td className="py-1.5">{item.usn}</td>
                          <td className="py-1.5 font-sans font-medium">{item.name}</td>
                          <td className="py-1.5 font-bold text-sky-700">{item.activation_code}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex justify-between items-center pt-2">
                  <button
                    onClick={downloadCodesCSV}
                    className="flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-xs font-semibold text-white shadow-md shadow-emerald-600/20 transition hover:bg-emerald-500"
                  >
                    <Download className="h-4 w-4" />
                    Download Codes CSV
                  </button>

                  <button
                    onClick={() => {
                      setUploadClassroom(null);
                      setUploadResult(null);
                    }}
                    className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                  >
                    Done
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* READ-ONLY OBSERVATION MODAL */}
      {observeClassroom && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-2xl rounded-3xl border border-sky-100 bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-sky-600" />
                  <h2 className="text-lg font-bold text-slate-900">Classroom Roster (Read-Only)</h2>
                </div>
                <p className="text-xs text-slate-500">
                  {observeClassroom.name} • {observeClassroom.enrolled_count} Students Enrolled
                </p>
              </div>
              <button
                onClick={() => setObserveClassroom(null)}
                className="text-slate-400 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {reissuedCode && (
              <div className="mt-4 flex items-center justify-between rounded-xl border border-sky-200 bg-sky-50 p-3 text-xs text-sky-800">
                <span>
                  Re-issued code for <strong>{reissuedCode.usn}</strong>:{' '}
                  <span className="font-mono font-bold text-sky-900">{reissuedCode.code}</span>
                </span>
                <span className="text-[11px] text-slate-500">(Valid 14 days)</span>
              </div>
            )}

            <div className="mt-4 max-h-96 overflow-y-auto rounded-xl border border-sky-100 bg-white shadow-sm">
              {isLoadingStudents ? (
                <div className="flex h-40 items-center justify-center text-slate-400">
                  <RefreshCw className="h-5 w-5 animate-spin text-sky-600" />
                </div>
              ) : classroomStudents.length === 0 ? (
                <div className="flex h-32 items-center justify-center text-xs text-slate-500">
                  No students enrolled in this classroom yet.
                </div>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-sky-100 bg-sky-50 text-slate-700 sticky top-0">
                    <tr>
                      <th className="p-3">USN</th>
                      <th className="p-3">Name</th>
                      <th className="p-3">Status</th>
                      <th className="p-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sky-100">
                    {classroomStudents.map((s) => (
                      <tr key={s.id} className="hover:bg-sky-50/40">
                        <td className="p-3 font-mono font-semibold text-sky-700">{s.usn}</td>
                        <td className="p-3 text-slate-800">{s.name}</td>
                        <td className="p-3">
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                              s.status === 'active'
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : 'bg-amber-50 text-amber-700 border border-amber-200'
                            }`}
                          >
                            {s.status}
                          </span>
                        </td>
                        <td className="p-3 text-right">
                          {s.status === 'awaiting_activation' && (
                            <button
                              onClick={() => handleReissueCode(s.id, s.usn)}
                              className="inline-flex items-center gap-1 rounded-lg border border-sky-200 bg-sky-50 px-2 py-1 text-[11px] font-semibold text-sky-700 hover:bg-sky-100"
                            >
                              <KeyRound className="h-3 w-3" />
                              Re-issue Code
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>

            <div className="mt-4 flex justify-end">
              <button
                onClick={() => setObserveClassroom(null)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
export default ClassroomsPage;
