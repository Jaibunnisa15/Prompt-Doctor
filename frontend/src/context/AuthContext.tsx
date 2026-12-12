import React, { createContext, useContext, useEffect, useState } from 'react';
import { getSupabase, isSupabaseConfigured } from '../lib/supabase';
import { dbService } from '../services/db';
import { UserProfile, Role } from '../types';

interface AuthContextType {
  user: UserProfile | null;
  isLoading: boolean;
  isConfigured: boolean;
  login: (email: string, password?: string) => Promise<{ success: boolean; error?: string }>;
  register: (name: string, email: string, password?: string) => Promise<{ success: boolean; error?: string }>;
  logout: () => Promise<void>;
  loginAsDemo: (role?: Role) => Promise<void>;
  resetPassword: (email: string) => Promise<{ success: boolean; message: string }>;
  updateProfile: (updates: Partial<UserProfile>) => Promise<void>;
  isAdmin: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const DEMO_USERS: Record<Role, UserProfile> = {
  user: {
    id: 'usr_demo_7721',
    email: 'alex.chen@promptdoctor.ai',
    full_name: 'Alex Chen',
    avatar_url: 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80',
    role: 'user',
    created_at: new Date(Date.now() - 30 * 86400000).toISOString(),
  },
  pro: {
    id: 'usr_pro_8812',
    email: 'elena.rostova@ai-architects.io',
    full_name: 'Dr. Elena Rostova',
    avatar_url: 'https://images.unsplash.com/photo-1580489944761-15a19d654956?w=150&auto=format&fit=crop&q=80',
    role: 'pro',
    created_at: new Date(Date.now() - 45 * 86400000).toISOString(),
  },
  admin: {
    id: 'usr_admin_001',
    email: 'admin@promptdoctor.ai',
    full_name: 'Marcus Vance (Platform Admin)',
    avatar_url: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80',
    role: 'admin',
    created_at: new Date(Date.now() - 90 * 86400000).toISOString(),
  },
};

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const isConfigured = isSupabaseConfigured();

  // Load existing session on initial load
  useEffect(() => {
    const initAuth = async () => {
      try {
        if (isSupabaseConfigured()) {
          const supabase = getSupabase();
          if (supabase) {
            const { data } = await supabase.auth.getSession();
            if (data.session?.user) {
              const profile = await dbService.getUserProfile(data.session.user.id);
              if (profile) {
                setUser(profile);
              } else {
                const newProfile: UserProfile = {
                  id: data.session.user.id,
                  email: data.session.user.email || 'user@supabase.io',
                  full_name: data.session.user.user_metadata?.full_name || 'Prompt User',
                  role: (data.session.user.user_metadata?.role as Role) || 'user',
                  created_at: new Date().toISOString(),
                };
                await dbService.updateUserProfile(newProfile.id, newProfile);
                setUser(newProfile);
              }
            }
          }
        } else {
          // Check local session
          const savedUserRaw = localStorage.getItem('pd_current_user');
          if (savedUserRaw) {
            const parsed = JSON.parse(savedUserRaw) as UserProfile;
            setUser(parsed);
          } else {
            // Default to demo user for instantaneous interactive testing
            const defaultDemo = DEMO_USERS.user;
            setUser(defaultDemo);
            localStorage.setItem('pd_current_user', JSON.stringify(defaultDemo));
            await dbService.seedSampleDataIfEmpty(defaultDemo.id);
          }
        }
      } catch (err) {
        console.error('Error initializing auth session:', err);
      } finally {
        setIsLoading(false);
      }
    };

    initAuth();
  }, []);

  const login = async (email: string, password = ''): Promise<{ success: boolean; error?: string }> => {
    setIsLoading(true);
    try {
      if (isSupabaseConfigured()) {
        const supabase = getSupabase();
        if (supabase) {
          const { data, error } = await supabase.auth.signInWithPassword({
            email,
            password,
          });
          if (error) {
            return { success: false, error: error.message };
          }
          if (data.user) {
            let profile = await dbService.getUserProfile(data.user.id);
            if (!profile) {
              profile = {
                id: data.user.id,
                email: data.user.email || email,
                full_name: data.user.user_metadata?.full_name || email.split('@')[0],
                role: 'user',
                created_at: new Date().toISOString(),
              };
              await dbService.updateUserProfile(profile.id, profile);
            }
            setUser(profile);
            await dbService.seedSampleDataIfEmpty(profile.id);
            return { success: true };
          }
        }
      }

      // Demo/Local login logic
      const id = 'usr_' + btoa(email).replace(/[^a-zA-Z0-9]/g, '').slice(0, 10);
      const role: Role = email.includes('admin') ? 'admin' : 'user';
      const localProfile: UserProfile = {
        id,
        email,
        full_name: email.split('@')[0].replace('.', ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
        role,
        created_at: new Date().toISOString(),
      };

      setUser(localProfile);
      localStorage.setItem('pd_current_user', JSON.stringify(localProfile));
      await dbService.updateUserProfile(localProfile.id, localProfile);
      await dbService.seedSampleDataIfEmpty(localProfile.id);
      return { success: true };
    } catch (err: any) {
      return { success: false, error: err?.message || 'Login failed' };
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (name: string, email: string, password = ''): Promise<{ success: boolean; error?: string }> => {
    setIsLoading(true);
    try {
      if (isSupabaseConfigured()) {
        const supabase = getSupabase();
        if (supabase) {
          const { data, error } = await supabase.auth.signUp({
            email,
            password,
            options: {
              data: {
                full_name: name,
                role: 'user',
              },
            },
          });
          if (error) {
            return { success: false, error: error.message };
          }
          if (data.user) {
            const profile: UserProfile = {
              id: data.user.id,
              email,
              full_name: name,
              role: 'user',
              created_at: new Date().toISOString(),
            };
            setUser(profile);
            await dbService.seedSampleDataIfEmpty(profile.id);
            return { success: true };
          }
        }
      }

      // Local register logic
      const id = 'usr_' + Date.now().toString(36);
      const newProfile: UserProfile = {
        id,
        email,
        full_name: name,
        role: 'user',
        created_at: new Date().toISOString(),
      };

      setUser(newProfile);
      localStorage.setItem('pd_current_user', JSON.stringify(newProfile));
      await dbService.updateUserProfile(newProfile.id, newProfile);
      await dbService.seedSampleDataIfEmpty(newProfile.id);
      return { success: true };
    } catch (err: any) {
      return { success: false, error: err?.message || 'Registration failed' };
    } finally {
      setIsLoading(false);
    }
  };

  const logout = async () => {
    if (isSupabaseConfigured()) {
      const supabase = getSupabase();
      if (supabase) {
        await supabase.auth.signOut();
      }
    }
    setUser(null);
    localStorage.removeItem('pd_current_user');
  };

  const loginAsDemo = async (role: Role = 'user') => {
    setIsLoading(true);
    const demoUser = DEMO_USERS[role];
    setUser(demoUser);
    localStorage.setItem('pd_current_user', JSON.stringify(demoUser));
    await dbService.updateUserProfile(demoUser.id, demoUser);
    await dbService.seedSampleDataIfEmpty(demoUser.id);
    setIsLoading(false);
  };

  const resetPassword = async (email: string) => {
    if (isSupabaseConfigured()) {
      const supabase = getSupabase();
      if (supabase) {
        const { error } = await supabase.auth.resetPasswordForEmail(email, {
          redirectTo: window.location.origin + '/auth?mode=reset',
        });
        if (error) return { success: false, message: error.message };
      }
    }
    return {
      success: true,
      message: `Password reset instructions have been dispatched to ${email}. Check your inbox!`,
    };
  };

  const updateProfile = async (updates: Partial<UserProfile>) => {
    if (!user) return;
    const updated = await dbService.updateUserProfile(user.id, updates);
    setUser(updated);
    localStorage.setItem('pd_current_user', JSON.stringify(updated));
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isConfigured,
        login,
        register,
        logout,
        loginAsDemo,
        resetPassword,
        updateProfile,
        isAdmin: user?.role === 'admin',
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
