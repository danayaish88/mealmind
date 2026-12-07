import { useEffect, useState } from 'react'
import { Animated, Easing } from 'react-native'
import { useReducedMotion } from './useReducedMotion'

// The hero doodle's gentle bob: up 6pt and back every 4s. Off with Reduce motion.
// Use the value as a translateY transform on an Animated.View.
export function useBob(): Animated.Value {
  const reduceMotion = useReducedMotion()
  const [offset] = useState(() => new Animated.Value(0))
  useEffect(() => {
    if (reduceMotion) {
      offset.setValue(0)
      return
    }
    const ease = Easing.inOut(Easing.ease)
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(offset, { toValue: -6, duration: 2000, easing: ease, useNativeDriver: true }),
        Animated.timing(offset, { toValue: 0, duration: 2000, easing: ease, useNativeDriver: true }),
      ]),
    )
    loop.start()
    return () => loop.stop()
  }, [reduceMotion, offset])
  return offset
}
