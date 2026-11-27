import { jsx as _jsx } from "react/jsx-runtime";
import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiRequest } from '../api/client';
const AuthContext = createContext(undefined);
export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const checkAuth = async () => {
        try {
            const userData = await apiRequest('/auth/me');
            setUser(userData);
        }
        catch {
            setUser(null);
        }
        finally {
            setIsLoading(false);
        }
    };
    useEffect(() => {
        checkAuth();
    }, []);
    const login = async (identifier, password) => {
        const userData = await apiRequest('/auth/login', {
            method: 'POST',
            body: JSON.stringify({ identifier, password }),
        });
        setUser(userData);
        return userData;
    };
    const logout = async () => {
        try {
            await apiRequest('/auth/logout', { method: 'POST' });
        }
        finally {
            setUser(null);
        }
    };
    return (_jsx(AuthContext.Provider, { value: { user, isLoading, login, logout, checkAuth }, children: children }));
};
export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
};
