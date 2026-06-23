import { motion } from "framer-motion"

export function Logo({ subtitle }: { subtitle?: string }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <svg width="26" height="26" viewBox="0 0 26 26" fill="none" className="shrink-0">
        <rect width="26" height="26" rx="7" fill="#1a1a2e" />
        <motion.path
          d="M6 17.5 C 10 17.5, 11 8.5, 15 8.5 C 18 8.5, 19 13, 21 13"
          stroke="#ffffff" strokeWidth="1.8" strokeLinecap="round" fill="none"
          initial={{ pathLength: 0, opacity: 0.4 }}
          animate={{ pathLength: 1, opacity: 1 }}
          transition={{ duration: 1.1, ease: [0.22, 1, 0.36, 1] }}
        />
        <motion.circle
          r="2" fill="#635bff" stroke="#fff" strokeWidth="1.2"
          initial={{ cx: 6, cy: 17.5 }}
          animate={{ cx: [6, 15, 21], cy: [17.5, 8.5, 13] }}
          transition={{ duration: 1.1, ease: [0.22, 1, 0.36, 1] }}
        />
      </svg>
      <div className="leading-none">
        <div className="text-[15px] font-semibold tracking-tight text-ink">Clearway</div>
        {subtitle && <div className="mt-0.5 text-[11px] text-ink-faint">{subtitle}</div>}
      </div>
    </div>
  )
}
