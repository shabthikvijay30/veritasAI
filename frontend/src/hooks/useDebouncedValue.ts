import { useEffect, useState } from 'react'

/**
 * Debounce rapid input changes (e.g. search boxes) to avoid unnecessary REST calls.
 */
export function useDebouncedValue<T>(value: T, delayMs: number = 250): T {
  const [debounced, setDebounced] = useState<T>(value)

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebounced(value)
    }, delayMs)
    return () => clearTimeout(timer)
  }, [delayMs, value])

  return debounced
}
