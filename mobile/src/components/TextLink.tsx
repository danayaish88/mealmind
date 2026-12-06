import { Pressable, StyleSheet, Text } from 'react-native'
import { colors, minTouchTarget, space, type } from '@/theme'

interface TextLinkProps {
  label: string
  onPress?: () => void
}

// The secondary action: an underlined navy link (body-strong) with a 44pt touch target.
export function TextLink({ label, onPress }: TextLinkProps) {
  return (
    <Pressable
      accessibilityRole="link"
      onPress={onPress}
      hitSlop={4}
      style={({ pressed }) => [styles.link, pressed && styles.pressed]}
    >
      <Text style={styles.label}>{label}</Text>
    </Pressable>
  )
}

const styles = StyleSheet.create({
  link: { minHeight: minTouchTarget, justifyContent: 'center', paddingHorizontal: space[1] },
  label: { ...type.bodyStrong, color: colors.navy, textDecorationLine: 'underline' },
  pressed: { opacity: 0.6 },
})
