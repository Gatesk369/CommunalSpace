import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "motion/react";
import CommunityPicker from "./CommunityPicker";
import { useFeedScope } from "../context/FeedScopeContext";
import { Bell } from "lucide-react";
import { Link } from "react-router-dom";

export default function Navbar1() {
  const [open, setOpen] = useState(false);
  const { scope, setScope, communities, myCommunityId, ready } = useFeedScope();
  const pickerRef = useRef(null);
  const UNREAD_COUNT = 67;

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

  const unreadLabel = UNREAD_COUNT > 99 ? "99+" : String(UNREAD_COUNT);
  const label = !ready
    ? "…"
    : scope === "everyone"
      ? "Everyone"
      : (communities.find((c) => c.id === scope)?.name ?? "Community");

  return (
    <nav className="font-google-sans bg-white border-b-2 border-cs-line w-full z-50 top-0 h-20 fixed">
      <div className="flex items-center justify-between w-full h-full">
        <div ref={pickerRef}>
          <motion.button
            disabled={!ready}
            whileHover={{ scale: 1.03 }}
            whileTap={{ scale: 0.97 }}
            onClick={() => setOpen((o) => !o)}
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
          <Link
            to="/notifications"
            aria-label={
              UNREAD_COUNT > 0
                ? `Notifications, ${UNREAD_COUNT} unread`
                : "Notifications"
            }
            className="relative w-11 h-11 rounded-full border-2 border-cs-line flex items-center justify-center text-cs-muted hover:text-cs-orange hover:border-cs-orange transition-colors"
          >
            <Bell size={20} />
            {UNREAD_COUNT > 0 && (
              <span className="absolute -top-1.5 -right-1.5 min-w-5 h-5 px-1 rounded-full bg-cs-red text-white text-[11px] font-bold flex items-center justify-center">
                {unreadLabel}
              </span>
            )}
          </Link>

          <div className="w-14 h-14 rounded-full bg-[radial-gradient(circle_at_35%_35%,theme(colors.cs-orange)_0%,theme(colors.cs-magenta)_60%,theme(colors.cs-purple)_100%)]" />
        </div>
      </div>
    </nav>
  );
}
