import { motion } from "motion/react";
import { formatTimeAgo } from "../utils/time";
import { useEffect, useRef } from "react";
import { useNotifications } from "../context/NotificationsContext";
import { useNavigate } from "react-router-dom";

function NotificationRow({ notification, onClick = () => {} }) {
  const { message, is_read, updated_at } = notification;

  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full flex items-start gap-3 px-4 py-3 text-left transition-colors hover:bg-cs-bg ${
        is_read ? "" : "bg-cs-bg/60"
      }`}
    >
      <div className="w-10 h-10 rounded-full bg-cs-magenta flex-shrink-0" />

      <div className="flex-1 min-w-0">
        <p
          className={`text-sm text-cs-ink break-words ${
            is_read ? "" : "font-semibold"
          }`}
        >
          {message}
        </p>
        <span
          className={`text-xs ${
            is_read ? "text-cs-muted" : "text-cs-orange font-medium"
          }`}
        >
          {formatTimeAgo(updated_at)}
        </span>
      </div>

      {!is_read && (
        <span className="w-2.5 h-2.5 rounded-full bg-cs-orange flex-shrink-0 mt-2" />
      )}
    </button>
  );
}

const NAVIGABLE_TYPES = new Set(["like", "comment"]);

export default function NotificationsPanel({ onClose }) {
  const navigate = useNavigate();
  const {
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
  } = useNotifications();

  const scrollRef = useRef(null);
  const sentinelRef = useRef(null);

  useEffect(() => {
    const root = scrollRef.current;
    const el = sentinelRef.current;
    if (!root || !el || !nextCursor || loading || loadingMore || loadMoreError)
      return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) loadMore();
      },
      { root, rootMargin: "200px" },
    );

    observer.observe(el);
    return () => observer.disconnect();
  }, [nextCursor, loading, loadingMore, loadMoreError, loadMore]);

  const isEmpty = notifications.length === 0;

  function handleRowClick(n) {
    markRead(n.id);
    if (NAVIGABLE_TYPES.has(n.notification_type) && n.post) {
      onClose();
      const query =
        n.notification_type === "comment" && n.comment
          ? `?comment=${n.comment}`
          : "";
      navigate(`/posts/${n.post}${query}`);
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: -8, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -8, scale: 0.97 }}
      transition={{ duration: 0.15 }}
      className="absolute right-0 top-full mt-6 w-96 max-w-[calc(100vw-2rem)] max-h-[70vh] flex flex-col bg-white border-2 border-cs-line rounded-2xl shadow-lg overflow-hidden font-google-sans"
    >
      <div className="flex items-center justify-between px-4 py-3 border-b-2 border-cs-line">
        <h2 className="text-base font-bold text-cs-ink">Notifications</h2>
        <button
          type="button"
          onClick={markAllRead}
          disabled={unreadCount === 0}
          className="text-xs font-semibold text-cs-orange disabled:opacity-40"
        >
          Mark all as read
        </button>
      </div>

      <div ref={scrollRef} className="overflow-y-auto">
        {isEmpty && loading && (
          <p className="px-4 py-8 text-sm text-cs-muted text-center">
            Loading...
          </p>
        )}

        {isEmpty && !loading && error && (
          <div className="px-4 py-8 text-center">
            <p className="text-sm text-cs-red mb-1">{error}</p>
            <button
              type="button"
              onClick={loadFirstPage}
              className="text-sm font-medium text-cs-coral hover:underline"
            >
              Try again
            </button>
          </div>
        )}

        {isEmpty && !loading && !error && (
          <p className="px-4 py-8 text-sm text-cs-muted text-center">
            You&apos;re all caught up.
          </p>
        )}

        {notifications.map((n) => (
          <NotificationRow
            key={n.id}
            notification={n}
            onClick={() => handleRowClick(n)}
          />
        ))}

        {nextCursor && <div ref={sentinelRef} className="h-px" />}

        {loadingMore && (
          <p className="text-cs-muted text-xs text-center py-3">
            Loading more...
          </p>
        )}

        {loadMoreError && (
          <div className="text-center py-3">
            <p className="text-cs-red text-xs mb-1">
              Couldn&apos;t load more notifications.
            </p>
            <button
              type="button"
              onClick={loadMore}
              className="text-xs font-medium text-cs-coral hover:underline"
            >
              Try again
            </button>
          </div>
        )}
      </div>
    </motion.div>
  );
}
