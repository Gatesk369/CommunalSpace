import { useState } from "react";
import { motion } from "motion/react";
import { Search, Check, Globe, House } from "lucide-react";

function Row({ icon: Icon, label, sublabel, active, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full flex items-center gap-3 px-4 py-2.5 text-left rounded-xl transition-colors hover:bg-cs-bg ${
        active ? "bg-cs-bg" : ""
      }`}
    >
      {Icon && <Icon size={18} className="text-cs-muted shrink-0" />}
      <span className="flex-1 min-w-0">
        <span className="block truncate font-medium">{label}</span>
        {sublabel && (
          <span className="block truncate text-xs text-cs-muted">
            {sublabel}
          </span>
        )}
      </span>
      {active && <Check size={18} className="text-cs-coral shrink-0" />}
    </button>
  );
}

export default function CommunityPicker({
  communities,
  myCommunityId,
  scope,
  onSelect,
}) {
  const [query, setQuery] = useState("");

  const q = query.trim().toLowerCase();
  const searching = q.length > 0;
  const mine = communities.find((c) => c.id === myCommunityId);

  const list = searching
    ? communities.filter((c) => c.name.toLowerCase().includes(q))
    : communities.filter((c) => c.id !== myCommunityId);

  return (
    <motion.div
      initial={{ opacity: 0, y: -8, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -8, scale: 0.97 }}
      transition={{ duration: 0.15 }}
      className="fixed top-28 left-1/2 -translate-x-1/2 z-50 w-80 bg-white border-2 border-cs-line rounded-2xl shadow-lg p-2 font-google-sans"
    >
      <div className="relative mb-2">
        <Search
          size={16}
          className="absolute left-3 top-1/2 -translate-y-1/2 text-cs-muted"
        />
        <input
          autoFocus
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search communities"
          className="w-full pl-9 pr-3 py-2 text-sm rounded-xl border-2 border-cs-line outline-none focus:border-cs-coral"
        />
      </div>

      <div className="max-h-72 overflow-y-auto">
        {!searching && (
          <>
            {mine && (
              <Row
                icon={House}
                label="My Community"
                sublabel={mine.name}
                active={scope === myCommunityId}
                onClick={() => onSelect(myCommunityId)}
              />
            )}
            <Row
              icon={Globe}
              label="Everyone"
              active={scope === "everyone"}
              onClick={() => onSelect("everyone")}
            />
            {list.length > 0 && <div className="my-2 h-px bg-cs-line" />}
          </>
        )}

        {list.map((c) => (
          <Row
            key={c.id}
            label={c.name}
            active={scope === c.id}
            onClick={() => onSelect(c.id)}
          />
        ))}

        {searching && list.length === 0 && (
          <p className="px-4 py-3 text-sm text-cs-muted">
            No communities match &quot;{query}&quot;.
          </p>
        )}
      </div>
    </motion.div>
  );
}
