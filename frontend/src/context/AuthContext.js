import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { fetchMe, login as apiLogin, setAuthToken, setStoreId } from '../services/api';

const AuthContext = createContext(null);

const STORAGE_TOKEN = 'optiflow_token';
const STORAGE_STORE = 'optiflow_store';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [stores, setStores] = useState([]);
  const [currentStore, setCurrentStoreState] = useState(null);
  const [loading, setLoading] = useState(true);

  const applyStore = useCallback((store, storeList) => {
    if (store) {
      setCurrentStoreState(store);
      setStoreId(store.store_code);
      localStorage.setItem(STORAGE_STORE, store.store_code);
    } else if (storeList?.length === 1) {
      setCurrentStoreState(storeList[0]);
      setStoreId(storeList[0].store_code);
      localStorage.setItem(STORAGE_STORE, storeList[0].store_code);
    } else {
      setCurrentStoreState(null);
      setStoreId(null);
      localStorage.removeItem(STORAGE_STORE);
    }
  }, []);

  const bootstrap = useCallback(async (token) => {
    setAuthToken(token);
    const data = await fetchMe();
    setUser(data.user);
    setStores(data.stores);

    const savedStore = localStorage.getItem(STORAGE_STORE);
    const matched = data.stores.find((s) => s.store_code === savedStore);
    applyStore(matched || null, data.stores);
  }, [applyStore]);

  useEffect(() => {
    const token = localStorage.getItem(STORAGE_TOKEN);
    if (!token) {
      setLoading(false);
      return;
    }
    bootstrap(token)
      .catch(() => {
        localStorage.removeItem(STORAGE_TOKEN);
        setAuthToken(null);
      })
      .finally(() => setLoading(false));
  }, [bootstrap]);

  const login = async (username, password) => {
    const data = await apiLogin(username, password);
    localStorage.setItem(STORAGE_TOKEN, data.token);
    setAuthToken(data.token);
    setUser(data.user);
    setStores(data.stores);
    applyStore(null, data.stores);
    return data;
  };

  const logout = () => {
    localStorage.removeItem(STORAGE_TOKEN);
    localStorage.removeItem(STORAGE_STORE);
    setAuthToken(null);
    setStoreId(null);
    setUser(null);
    setStores([]);
    setCurrentStoreState(null);
  };

  const setCurrentStore = (storeCode) => {
    const store = stores.find((s) => s.store_code === storeCode);
    applyStore(store || null, stores);
  };

  const value = useMemo(
    () => ({
      user,
      stores,
      currentStore,
      loading,
      isAuthenticated: !!user,
      login,
      logout,
      setCurrentStore,
    }),
    [user, stores, currentStore, loading]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
