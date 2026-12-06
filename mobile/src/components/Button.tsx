import { Pressable, StyleSheet, Text } from 'react-native'
import { colors, radius, type } from '@/theme'
import { ArrowIcon } from './ArrowIcon'

interface ButtonProps {
  label: string
  onPress?: () => void
  /** Show the trailing arrow. */
  arrow?: boolean
  /** 'onLight' (default): red pill, butter label. 'onNavy': butter pill, navy label. */
  variant?: 'onLight' | 'onNavy'
}

// Component: Button. The one primary action per screen (CLAUDE.md > Components).
export function Button({ label, onPress, arrow = false, variant = 'onLight' }: ButtonProps) {
  const fg = variant === 'onLight' ? colors.butter : colors.navy
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: variant === 'onLight' ? colors.red : colors.butter },
        pressed && styles.pressed,
      ]}
    >
      <Text style={[type.section, { color: fg }]}>{label}</Text>
      {arrow && <ArrowIcon color={fg} />}
    </Pressable>
  )
}

const styles = StyleSheet.create({
  button: {
    alignSelf: 'stretch',
    height: 62,
    borderRadius: radius.pill,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 10,
  },
  pressed: { opacity: 0.85 },
})
