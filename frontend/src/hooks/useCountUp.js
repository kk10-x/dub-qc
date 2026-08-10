import { useEffect, useRef } from 'react'
import gsap from 'gsap'

// Tween a number from its previous value to `value` and write it into the ref'd
// element's text. Respects prefers-reduced-motion.
export function useCountUp(value, { decimals = 0, duration = 0.8 } = {}) {
  const ref = useRef(null)
  const prev = useRef(0)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduce) {
      el.textContent = value.toFixed(decimals)
      prev.current = value
      return
    }
    const obj = { n: prev.current }
    const tween = gsap.to(obj, {
      n: value,
      duration,
      ease: 'expo.out',
      onUpdate: () => { el.textContent = obj.n.toFixed(decimals) },
    })
    prev.current = value
    return () => tween.kill()
  }, [value, decimals, duration])

  return ref
}
