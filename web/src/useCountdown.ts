import { useEffect, useState } from 'react'

// Secondes restantes avant de pouvoir réessayer ; start(n) relance le décompte.
export function useCountdown(initial = 0) {
  const [left, setLeft] = useState(initial)

  useEffect(() => {
    if (left <= 0) return
    const timer = setTimeout(() => setLeft(left - 1), 1000)
    return () => clearTimeout(timer)
  }, [left])

  return [left, setLeft] as const
}
