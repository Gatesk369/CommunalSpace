import { motion } from "motion/react";
import { countChars } from "../utils/text";

export default function CharCounter({ value, max, shakeKey = 0 }) {
  const count = countChars(value);
  if (count < max - 40) return null;

  const isOver = count > max;

  return (
    <motion.span
      key={shakeKey}
      animate={shakeKey > 0 ? { x: [0, -6, 6, -4, 4, 0] } : undefined}
      transition={{ duration: 0.35 }}
      className={`inline-block text-xs font-medium ${
        isOver ? "text-cs-red font-bold" : "text-cs-muted"
      }`}
    >
      {count}/{max}
    </motion.span>
  );
}
