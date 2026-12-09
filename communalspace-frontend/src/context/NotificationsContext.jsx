import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  getNotifications,
  getUnreadCount,
  markNotificationRead,
  markAllNotificationsRead,
} from "../api/notifications";

import { extractCursor } from "../utils/pagination";

const NotificationsContext = createContext(null);

const POLL_MS = 60_000;

function mergeById(prev, incoming) {
  const seen = new Set(prev.map((n) => n.id));
  return [...prev, ...incoming.filter((n) => !seen.has(n.id))];
}

export function NotificationsProvider({ children }) {
  const [unreadCount, setUnreadCount] = useState(0);

  const [notifications, setNotifications] = useState([]);
  const [nextCursor, setNextCursor] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState("");
  const [loadMoreError, setLoadMoreError] = useState("");
  const listVersion = useRef(0);

  // badge polling (unchanged from 3a)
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

  // called when the panel opens; any cached list stays visible while this runs
  const loadFirstPage = useCallback(async () => {
    const version = ++listVersion.current;
    setLoading(true);
    setLoadingMore(false);
    setError("");
    setLoadMoreError("");

    try {
      const data = await getNotifications();
      if (version !== listVersion.current) return;

      setNotifications(data.results);
      setNextCursor(data.next ? extractCursor(data.next) : null);
    } catch (err) {
      if (version === listVersion.current) setError(err.message);
    } finally {
      if (version === listVersion.current) setLoading(false);
    }
  }, []);

  const loadMore = useCallback(async () => {
    if (!nextCursor || loadingMore) return;
    const version = listVersion.current;

    setLoadingMore(true);
    setLoadMoreError("");

    try {
      const data = await getNotifications({ cursor: nextCursor });
      if (version !== listVersion.current) return; // a newer open took over

      setNotifications((prev) => mergeById(prev, data.results));
      setNextCursor(data.next ? extractCursor(data.next) : null);
    } catch (err) {
      if (version === listVersion.current) setLoadMoreError(err.message);
    } finally {
      if (version === listVersion.current) setLoadingMore(false);
    }
  }, [nextCursor, loadingMore]);

  const markRead = useCallback(
    async (id) => {
      const target = notifications.find((n) => n.id === id);
      if (!target || target.is_read) return;

      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)),
      );
      setUnreadCount((c) => Math.max(0, c - 1));

      try {
        await markNotificationRead(id);
      } catch {
        setNotifications((prev) =>
          prev.map((n) => (n.id === id ? { ...n, is_read: false } : n)),
        );
        setUnreadCount((c) => c + 1);
      }
    },
    [notifications],
  );

  const markAllRead = useCallback(async () => {
    if (unreadCount === 0) return;

    const prevNotifications = notifications;
    const prevCount = unreadCount;

    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    setUnreadCount(0);

    try {
      await markAllNotificationsRead();
    } catch {
      setNotifications(prevNotifications);
      setUnreadCount(prevCount);
    }
  }, [notifications, unreadCount]);

  const value = useMemo(
    () => ({
      unreadCount,
      setUnreadCount,
      notifications,
      setNotifications,
      nextCursor,
      loading,
      loadingMore,
      error,
      loadMoreError,
      loadFirstPage,
      loadMore,
      markRead,
      markAllRead,
    }),
    [
      unreadCount,
      notifications,
      nextCursor,
      loading,
      loadingMore,
      error,
      loadMoreError,
      loadFirstPage,
      loadMore,
      markRead,
      markAllRead,
    ],
  );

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
