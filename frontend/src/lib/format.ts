// Indian-context number formatting (lakh / crore, Indian digit grouping).

export const inGroup = (n: number): string => {
  const x = Math.round(n)
  const s = String(Math.abs(x))
  if (s.length <= 3) return (x < 0 ? "-" : "") + s
  const last3 = s.slice(-3)
  const rest = s.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",")
  return (x < 0 ? "-" : "") + rest + "," + last3
}

export const compact = (n: number): string => {
  if (n >= 1e7) return (n / 1e7).toFixed(n >= 1e8 ? 0 : 1) + " Cr"
  if (n >= 1e5) return (n / 1e5).toFixed(n >= 1e6 ? 0 : 1) + " L"
  if (n >= 1e3) return (n / 1e3).toFixed(n >= 1e4 ? 0 : 1) + "k"
  return inGroup(n)
}

export const num = (n: number, d = 0): string =>
  n.toLocaleString("en-IN", { maximumFractionDigits: d, minimumFractionDigits: d })

export const ordinal = (n: number): string => {
  const s = ["th", "st", "nd", "rd"]
  const v = n % 100
  return n + (s[(v - 20) % 10] || s[v] || s[0])
}
