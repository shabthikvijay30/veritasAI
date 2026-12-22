import type { HTMLAttributes, ReactNode } from 'react'

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode
  padded?: boolean
}

export default function Card({
  children,
  padded = true,
  className = '',
  ...rest
}: CardProps) {
  return (
    <div
      className={`rounded-2xl border border-slate-200/90 bg-white/90 shadow-sm backdrop-blur-md transition-all duration-200 dark:border-slate-800/80 dark:bg-obsidian-900/75 dark:shadow-lg dark:shadow-black/25 ${
        padded ? 'p-5 sm:p-6' : ''
      } ${className}`}
      {...rest}
    >
      {children}
    </div>
  )
}
