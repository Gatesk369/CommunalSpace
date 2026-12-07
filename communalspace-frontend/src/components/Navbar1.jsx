import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "motion/react";
import CommunityPicker from "./CommunityPicker";

// TEMP: hardcoded until step 2 (real data + context)
const COMMUNITIES = [
  { id: 1, name: "Kisaasi" },
  { id: 2, name: "Kyanja" },
  { id: 3, name: "Ntinda" },
  { id: 4, name: "Bukoto" },
  { id: 5, name: "Najjera" },
  { id: 6, name: "Kira" },
];
const MY_COMMUNITY_ID = 1;

export default function Navbar1() {
  const [open, setOpen] = useState(false);
  const [scope, setScope] = useState(MY_COMMUNITY_ID);
  const pickerRef = useRef(null);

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

  const label =
    scope === "everyone"
      ? "Everyone"
      : (COMMUNITIES.find((c) => c.id === scope)?.name ?? "Community");

  return (
    <nav className="font-google-sans bg-white border-b-2 border-cs-line w-full z-50 top-0 h-20 fixed">
      <div className="flex items-center justify-between w-full h-full">
        <div ref={pickerRef}>
          <motion.button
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
                communities={COMMUNITIES}
                myCommunityId={MY_COMMUNITY_ID}
                scope={scope}
                onSelect={handleSelect}
              />
            )}
          </AnimatePresence>
        </div>

        <div className="absolute top-1/2 right-8 -translate-y-1/2 z-50">
          <div className="w-14 h-14 rounded-full bg-[radial-gradient(circle_at_35%_35%,theme(colors.cs-orange)_0%,theme(colors.cs-magenta)_60%,theme(colors.cs-purple)_100%)]" />
        </div>
      </div>
    </nav>
  );
}
