import { Pressable, StyleSheet, Text, View } from 'react-native'
import { colors, lineWidth, radius, type } from '@/theme'
import { Doodle, doodleAspect } from './Doodle'
import type { DoodleName } from './doodles'

interface CategoryCircleProps {
  label: string
  doodle: DoodleName
  /** The doodle's width inside the circle, about 40 to 50pt. Its height follows the art. */
  doodleWidth: number
  onPress?: () => void
}

const CIRCLE = 68

// Component: Category circle. A 68pt cream circle with a navy outline and one
// doodle, with a caption under it. Shown four in a row (CLAUDE.md > Components).
export function CategoryCircle({ label, doodle, doodleWidth, onPress }: CategoryCircleProps) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      onPress={onPress}
      style={({ pressed }) => [styles.item, pressed && styles.pressed]}
    >
      <View style={styles.circle}>
        <Doodle name={doodle} width={doodleWidth} height={doodleWidth / doodleAspect(doodle)} />
      </View>
      <Text style={styles.label}>{label}</Text>
    </Pressable>
  )
}

const styles = StyleSheet.create({
  item: { flex: 1, alignItems: 'center', gap: 10 },
  circle: {
    width: CIRCLE,
    height: CIRCLE,
    borderRadius: radius.pill,
    borderWidth: lineWidth,
    borderColor: colors.navy,
    backgroundColor: colors.cream,
    alignItems: 'center',
    justifyContent: 'center',
  },
  label: { ...type.caption, color: colors.navy, textAlign: 'center' },
  pressed: { opacity: 0.7 },
})
