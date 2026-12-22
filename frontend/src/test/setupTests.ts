import '@testing-library/jest-dom/vitest'

// Provide ResizeObserver stub for Recharts ResponsiveContainer in jsdom.
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

globalThis.ResizeObserver = ResizeObserverStub

// Provide clean in-memory Storage polyfill when Node's experimental localStorage is disabled.
class MemoryStorage implements Storage {
  private store = new Map<string, string>()

  get length(): number {
    return this.store.size
  }

  clear(): void {
    this.store.clear()
  }

  getItem(key: string): string | null {
    return this.store.has(key) ? (this.store.get(key) ?? null) : null
  }

  key(index: number): string | null {
    return Array.from(this.store.keys())[index] ?? null
  }

  removeItem(key: string): void {
    this.store.delete(key)
  }

  setItem(key: string, value: string): void {
    this.store.set(key, String(value))
  }
}

const memoryStorage = new MemoryStorage()
Object.defineProperty(window, 'localStorage', {
  value: memoryStorage,
  configurable: true,
})
Object.defineProperty(globalThis, 'localStorage', {
  value: memoryStorage,
  configurable: true,
})
