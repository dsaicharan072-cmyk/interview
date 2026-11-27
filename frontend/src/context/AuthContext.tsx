import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

export interface User {
  id: string;
  role: 'admin' | 'faculty' | 'student';
  name: string;
  email?: string;
  usn?: string;
  status: 'pending_approval' | 'active' | 'rejected' | 'disabled' | 'awaiting_activation';
  department?: string;
  year?: number;
  photo_path?: string;
}

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  login: (identifier: string, password: string) => Promise<User>;
  activate: (usn: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const checkAuth = async () => {
    try {
      const userData = await apiRequest<User>('/auth/me');
      setUser(userData);
    } catch {
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    checkAuth();
  }, []);

  const login = async (identifier: string, password: string): Promise<User> => {
    const userData = await apiRequest<User>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ identifier, password }),
    });
    setUser(userData);
    return userData;
  };

  const activate = async (usn: string, password: string): Promise<User> => {
    const userData = await apiRequest<User>('/auth/activate', {
      method: 'POST',
      body: JSON.stringify({ usn: usn.trim().toUpperCase(), password }),
    });
    setUser(userData);
    return userData;
  };

  const logout = async () => {
    try {
      await apiRequest('/auth/logout', { method: 'POST' });
    } finally {
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, isLoading, login, activate, logout, checkAuth }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
