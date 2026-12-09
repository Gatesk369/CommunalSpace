import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "motion/react";
import CommunityPicker from "./CommunityPicker";
import { useFeedScope } from "../context/FeedScopeContext";
import { Bell } from "lucide-react";
import NotificationsPanel from "./NotificationsPanel";
import { useNotifications } from "../context/NotificationsContext";

// TEMP: hardcoded until the notifications context is wired up (step 3)
const ago = (minutes) => new Date(Date.now() - minutes * 60_000).toISOString();

const INITIAL_NOTIFICATIONS = [
  {
    id: 1,
    message: "Sam and 3 others liked your post.",
    is_read: false,
    updated_at: ago(5),
  },
  {
    id: 2,
    message: 'Amina commented: "Count me in for Saturday!"',
    is_read: false,
    updated_at: ago(42),
  },
  {
    id: 3,
    message: "Your report was reviewed and the content was taken down.",
    is_read: false,
    updated_at: ago(180),
  },
  {
    id: 4,
    message: "Joel liked your post.",
    is_read: true,
    updated_at: ago(60 * 26),
  },
  {
    id: 5,
    message: "Kisaasi Hardware was approved.",
    is_read: true,
    updated_at: ago(60 * 24 * 3),
  },
  {
    id: 6,
    message: 'Ruth replied to your comment: "Thanks, see you there!"',
    is_read: true,
    updated_at: ago(60 * 24 * 9),
  },
];
export default function Navbar1() {
  const [open, setOpen] = useState(false);
  const { scope, setScope, communities, myCommunityId, ready } = useFeedScope();
  const pickerRef = useRef(null);
  const { unreadCount } = useNotifications();

  useEffect(() => {
    if (!open) return;

    function handlePointerDown(e) {
      if (pickerRef.current && !pickerRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    function handleKeyDown(e) {
      if (e.key === "Escape") setOpen(false);
    }

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  function handleSelect(next) {
    setScope(next);
    setOpen(false);
  }

  const label = !ready
    ? "…"
    : scope === "everyone"
      ? "Everyone"
      : (communities.find((c) => c.id === scope)?.name ?? "Community");

  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState(INITIAL_NOTIFICATIONS);
  const notifRef = useRef(null);

  const unreadLabel = unreadCount > 99 ? "99+" : String(unreadCount);

  function handleNotificationClick(id) {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)),
    );
  }

  function handleMarkAllRead() {
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
  }

  useEffect(() => {
    if (!notifOpen) return;

    function handlePointerDown(e) {
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setNotifOpen(false);
      }
    }
    function handleKeyDown(e) {
      if (e.key === "Escape") setNotifOpen(false);
    }

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [notifOpen]);

  return (
    <nav className="font-google-sans bg-white border-b-2 border-cs-line w-full z-50 top-0 h-20 fixed">
      <div className="flex items-center justify-between w-full h-full">
        <div ref={pickerRef}>
          <motion.button
            disabled={!ready}
            whileHover={{ scale: 1.03 }}
            whileTap={{ scale: 0.97 }}
            onClick={() => {
              setNotifOpen(false);
              setOpen((o) => !o);
            }}
            aria-haspopup="listbox"
            aria-expanded={open}
            className="absolute -top-15 left-1/2 -translate-x-1/2 h-40 w-50 bg-[linear-gradient(theme(colors.cs-coral)_0%,theme(colors.cs-orange)_60%)] rounded-[50%] flex items-center justify-center z-50"
          >
            <span className="pt-10 max-w-40 truncate text-white text-[28px] font-semibold">
              {label}
            </span>
          </motion.button>

          <AnimatePresence>
            {open && (
              <CommunityPicker
                communities={communities}
                myCommunityId={myCommunityId}
                scope={scope}
                onSelect={handleSelect}
              />
            )}
          </AnimatePresence>
        </div>

        <div className="absolute top-1/2 right-8 -translate-y-1/2 z-50 flex items-center gap-4">
          <div ref={notifRef} className="relative">
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                setNotifOpen((o) => !o);
              }}
              aria-haspopup="true"
              aria-expanded={notifOpen}
              aria-label={
                unreadCount > 0
                  ? `Notifications, ${unreadCount} unread`
                  : "Notifications"
              }
              className={`relative w-11 h-11 rounded-full border-2 flex items-center justify-center transition-colors hover:text-cs-orange hover:border-cs-orange ${
                notifOpen
                  ? "text-cs-orange border-cs-orange"
                  : "text-cs-muted border-cs-line"
              }`}
            >
              <Bell size={20} />
              {unreadCount > 0 && (
                <span className="absolute -top-1.5 -right-1.5 min-w-5 h-5 px-1 rounded-full bg-cs-red text-white text-[11px] font-bold flex items-center justify-center">
                  {unreadLabel}
                </span>
              )}
            </button>

            <AnimatePresence>
              {notifOpen && (
                <NotificationsPanel
                  notifications={notifications}
                  onItemClick={handleNotificationClick}
                  onMarkAllRead={handleMarkAllRead}
                />
              )}
            </AnimatePresence>
          </div>

          <div className="w-14 h-14 rounded-full bg-[radial-gradient(circle_at_35%_35%,theme(colors.cs-orange)_0%,theme(colors.cs-magenta)_60%,theme(colors.cs-purple)_100%)]" />
        </div>
      </div>
    </nav>
  );
}
