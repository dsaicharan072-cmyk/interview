import React, { useEffect, useRef, useState } from 'react';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import {
  User as UserIcon,
  Camera,
  Upload,
  Lock,
  CheckCircle2,
  AlertCircle,
  Eye,
  EyeOff,
} from 'lucide-react';

interface StudentProfile {
  id: string;
  name: string;
  usn: string;
  email?: string;
  department?: string;
  year?: number;
  photo_url?: string;
  classroom?: {
    id: string;
    name: string;
    year: number;
    section?: string;
    faculty: string[];
  };
}

export const StudentProfilePage: React.FC = () => {
  const { user, checkAuth } = useAuth();
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Photo Upload State
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [isUploadingPhoto, setIsUploadingPhoto] = useState(false);
  const [photoMessage, setPhotoMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  // Password Change State
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showOldPass, setShowOldPass] = useState(false);
  const [showNewPass, setShowNewPass] = useState(false);
  const [isChangingPassword, setIsChangingPassword] = useState(false);
  const [passMessage, setPassMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const fetchProfile = async () => {
    setIsLoading(true);
    try {
      const res = await apiRequest<StudentProfile>('/students/me');
      setProfile(res);
      if (res.photo_url) {
        setPreviewUrl(res.photo_url);
      }
    } catch (err: any) {
      setPhotoMessage({ type: 'error', text: err?.message || 'Failed to fetch profile.' });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchProfile();
  }, []);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    setPhotoMessage(null);
    const file = e.target.files?.[0];
    if (!file) return;

    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setPhotoMessage({ type: 'error', text: 'Please select a valid JPEG, PNG, or WebP image.' });
      return;
    }

    if (file.size > 2 * 1024 * 1024) {
      setPhotoMessage({ type: 'error', text: 'Image file size must not exceed 2 MB.' });
      return;
    }

    setSelectedFile(file);
    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);
  };

  const handleUploadPhoto = async () => {
    if (!selectedFile) return;
    setIsUploadingPhoto(true);
    setPhotoMessage(null);

    try {
      const formData = new FormData();
      formData.append('file', selectedFile);

      const res = await apiRequest<{ photo_url: string }>('/students/me/photo', {
        method: 'POST',
        body: formData,
      });

      setPreviewUrl(res.photo_url);
      setSelectedFile(null);
      setPhotoMessage({
        type: 'success',
        text: 'Profile photo updated! This photo now appears on your faculty lecture hall face card.',
      });
      await checkAuth();
      await fetchProfile();
    } catch (err: any) {
      setPhotoMessage({ type: 'error', text: err?.message || 'Failed to upload photo.' });
    } finally {
      setIsUploadingPhoto(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPassMessage(null);

    if (newPassword.length < 8) {
      setPassMessage({ type: 'error', text: 'New password must be at least 8 characters long.' });
      return;
    }

    if (newPassword !== confirmPassword) {
      setPassMessage({ type: 'error', text: 'New password and confirmation do not match.' });
      return;
    }

    setIsChangingPassword(true);
    try {
      await apiRequest('/students/me/change-password', {
        method: 'POST',
        body: JSON.stringify({
          old_password: oldPassword,
          new_password: newPassword,
        }),
      });

      setPassMessage({ type: 'success', text: 'Password successfully changed!' });
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err: any) {
      setPassMessage({ type: 'error', text: err?.message || 'Failed to update password.' });
    } finally {
      setIsChangingPassword(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-sky-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      {/* Header Banner */}
      <div className="rounded-3xl border border-sky-100 bg-white p-8 shadow-md shadow-sky-500/5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700 border border-sky-200">
            <UserIcon className="h-5 w-5" />
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-sky-600">
              Account Governance
            </span>
            <h1 className="text-2xl font-extrabold text-slate-900">Candidate Profile & Settings</h1>
          </div>
        </div>
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        {/* Left Col: Photo Upload with Cropping / Preview */}
        <div className="rounded-3xl border border-sky-100 bg-white p-6 space-y-5 shadow-sm">
          <div className="flex items-center justify-between border-b border-sky-100 pb-4">
            <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Camera className="h-4 w-4 text-sky-600" />
              <span>Face Card Photo Upload</span>
            </h3>
            <span className="text-[10px] text-slate-500 uppercase tracking-wider font-semibold">
              Max 2 MB (JPEG/PNG/WebP)
            </span>
          </div>

          {photoMessage && (
            <div
              className={`rounded-2xl p-3.5 text-xs flex items-center gap-2 ${
                photoMessage.type === 'success'
                  ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border border-rose-200 bg-rose-50 text-rose-700'
              }`}
            >
              {photoMessage.type === 'success' ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
              ) : (
                <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
              )}
              <span>{photoMessage.text}</span>
            </div>
          )}

          {/* Interactive Preview Comparison */}
          <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-sky-200 bg-sky-50/40 p-6 text-center space-y-4">
            {/* Faculty Face Card Mockup Preview */}
            <div className="space-y-1 text-center">
              <span className="text-[10px] uppercase tracking-wider text-sky-700 font-bold">
                Faculty Classroom View Preview:
              </span>
              <div className="mx-auto flex h-24 w-24 items-center justify-center overflow-hidden rounded-full border-2 border-sky-500/50 bg-white shadow-md shadow-sky-500/10">
                {previewUrl ? (
                  <img
                    src={previewUrl}
                    alt="Candidate Avatar Preview"
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <span className="text-xl font-black text-sky-700">
                    {user?.name?.charAt(0) || 'U'}
                  </span>
                )}
              </div>
              <p className="text-xs font-bold text-slate-900 pt-1">{user?.name || 'Candidate'}</p>
              <p className="text-[10px] font-mono text-slate-500">{user?.usn || '1MS21CS001'}</p>
            </div>

            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileSelect}
              accept="image/jpeg,image/png,image/webp"
              className="hidden"
            />

            <div className="flex flex-wrap justify-center gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="flex items-center gap-2 rounded-xl bg-sky-50 border border-sky-200 px-4 py-2 text-xs font-semibold text-sky-800 transition hover:bg-sky-100"
              >
                <Upload className="h-3.5 w-3.5 text-sky-600" />
                <span>Choose Photo</span>
              </button>

              {selectedFile && (
                <button
                  type="button"
                  onClick={handleUploadPhoto}
                  disabled={isUploadingPhoto}
                  className="flex items-center gap-2 rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-50"
                >
                  {isUploadingPhoto ? 'Sanitizing...' : 'Save & Publish Photo'}
                </button>
              )}
            </div>

            <p className="text-[11px] text-slate-500 max-w-xs">
              Photos are sanitized via Pillow, EXIF tags are stripped, and images are resized to 512x512.
            </p>
          </div>

          {/* Details Overview */}
          <div className="space-y-2 rounded-2xl border border-sky-100 bg-sky-50/40 p-4 text-xs">
            <h4 className="font-bold text-slate-900 text-xs mb-2">Enrolled Student Details</h4>
            <div className="grid grid-cols-2 gap-2 text-slate-600">
              <p>USN: <strong className="text-slate-900 font-mono">{user?.usn || 'N/A'}</strong></p>
              <p>Full Name: <strong className="text-slate-900">{user?.name}</strong></p>
              <p>Year: <strong className="text-slate-900">{profile?.year ? `Year ${profile.year}` : 'N/A'}</strong></p>
              <p>Department: <strong className="text-slate-900">{profile?.department || 'Engineering'}</strong></p>
              <p className="col-span-2">
                Classroom:{' '}
                <strong className="text-sky-700">
                  {profile?.classroom?.name || 'Not Enrolled'}
                </strong>
              </p>
            </div>
          </div>
        </div>

        {/* Right Col: Change Password */}
        <div className="rounded-3xl border border-sky-100 bg-white p-6 space-y-5 shadow-sm">
          <div className="flex items-center justify-between border-b border-sky-100 pb-4">
            <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Lock className="h-4 w-4 text-sky-600" />
              <span>Change Account Password</span>
            </h3>
            <span className="text-[10px] text-slate-500 uppercase tracking-wider font-semibold">
              Argon2id Hashed
            </span>
          </div>

          {passMessage && (
            <div
              className={`rounded-2xl p-3.5 text-xs flex items-center gap-2 ${
                passMessage.type === 'success'
                  ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border border-rose-200 bg-rose-50 text-rose-700'
              }`}
            >
              {passMessage.type === 'success' ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
              ) : (
                <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
              )}
              <span>{passMessage.text}</span>
            </div>
          )}

          <form onSubmit={handleChangePassword} className="space-y-4 text-xs">
            {/* Current Password */}
            <div className="space-y-1.5">
              <label className="font-semibold text-slate-700">Current Password</label>
              <div className="relative">
                <input
                  type={showOldPass ? 'text' : 'password'}
                  required
                  value={oldPassword}
                  onChange={(e) => setOldPassword(e.target.value)}
                  placeholder="Enter current password"
                  className="w-full rounded-2xl border border-sky-200 bg-white px-3.5 py-2.5 text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                />
                <button
                  type="button"
                  onClick={() => setShowOldPass(!showOldPass)}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-700"
                >
                  {showOldPass ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            {/* New Password */}
            <div className="space-y-1.5">
              <label className="font-semibold text-slate-700">New Password (Min 8 Characters)</label>
              <div className="relative">
                <input
                  type={showNewPass ? 'text' : 'password'}
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="At least 8 characters"
                  className="w-full rounded-2xl border border-sky-200 bg-white px-3.5 py-2.5 text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                />
                <button
                  type="button"
                  onClick={() => setShowNewPass(!showNewPass)}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-700"
                >
                  {showNewPass ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            {/* Confirm New Password */}
            <div className="space-y-1.5">
              <label className="font-semibold text-slate-700">Confirm New Password</label>
              <input
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Repeat new password"
                className="w-full rounded-2xl border border-sky-200 bg-white px-3.5 py-2.5 text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
              />
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={isChangingPassword}
                className="w-full rounded-2xl bg-sky-600 py-3 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-50"
              >
                {isChangingPassword ? 'Updating Password...' : 'Update Password'}
              </button>
            </div>
          </form>

          <div className="rounded-2xl border border-sky-100 bg-sky-50/40 p-4 space-y-1 text-[11px] text-slate-500">
            <p className="font-bold text-slate-700">Password Security Policy:</p>
            <p>• Never share your credentials or one-time activation codes.</p>
            <p>• 5 consecutive failed sign-ins trigger an automatic 15-minute lockout.</p>
          </div>
        </div>
      </div>
    </div>
  );
};
export default StudentProfilePage;
