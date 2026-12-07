import { createContext, useContext, useState } from "react";
import { loginRequest } from "../api/auth";
import { clearStoredScope } from "../utils/feedScopeStorage";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(localStorage.getItem("access") || null);

  async function login(email, password) {
    const data = await loginRequest(email, password);
    clearStoredScope();
    localStorage.setItem("access", data.access);
    localStorage.setItem("refresh", data.refresh);
    setToken(data.access);
  }

  function logout() {
    clearStoredScope();
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    setToken(null);
  }

  return (
    <AuthContext.Provider value={{ token, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  return useContext(AuthContext);
}
