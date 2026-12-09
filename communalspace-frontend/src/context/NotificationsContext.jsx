import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { getUnreadCount } from "../api/notifications";

const NotificationsContext = createContext(null);

const POLL_MS = 60_000;

export function NotificationsProvider({ children }) {
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let ignore = false;

    async function load() {
      try {
        const data = await getUnreadCount();
        if (!ignore) setUnreadCount(data.count);
      } catch {
        // the badge is best-effort: keep the last known count
      }
    }

    load();

    const intervalId = setInterval(() => {
      if (document.visibilityState === "visible") load();
    }, POLL_MS);

    function handleVisibility() {
      if (document.visibilityState === "visible") load();
    }
    document.addEventListener("visibilitychange", handleVisibility);

    return () => {
      ignore = true;
      clearInterval(intervalId);
      document.removeEventListener("visibilitychange", handleVisibility);
    };
  }, []);

  const value = useMemo(() => ({ unreadCount, setUnreadCount }), [unreadCount]);

  return (
    <NotificationsContext.Provider value={value}>
      {children}
    </NotificationsContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useNotifications() {
  return useContext(NotificationsContext);
}
