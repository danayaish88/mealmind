import type { ReactNode } from 'react'
import { Pressable, StyleSheet } from 'react-native'
import { colors, radius } from '@/theme'

interface IconButtonProps {
  /** Read out by screen readers in place of a visible label. */
  accessibilityLabel: string
  onPress?: () => void
  /** For a toggle such as the favourite heart: whether it's on. Leave out for plain buttons. */
  selected?: boolean
  /** The icon, drawn in colors.butter. */
  children: ReactNode
}

// Component: Icon button. A 48pt navy circle with a butter icon, for screen
// controls such as back and save (CLAUDE.md > Components).
export function IconButton({ accessibilityLabel, onPress, selected, children }: IconButtonProps) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      onPress={onPress}
      accessibilityState={selected === undefined ? undefined : { selected }}
      style={({ pressed }) => [styles.button, pressed && styles.pressed]}
    >
      {children}
    </Pressable>
  )
}

const styles = StyleSheet.create({
  button: {
    width: 48,
    height: 48,
    borderRadius: radius.pill,
    backgroundColor: colors.navy,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.85 },
})
