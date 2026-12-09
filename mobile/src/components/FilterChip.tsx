import { Pressable, StyleSheet, Text } from 'react-native'
import { colors, fonts, lineWidth, radius, space, type } from '@/theme'

interface FilterChipProps {
  label: string
  selected: boolean
  onPress: () => void
}

// A filter toggle from the Home artboard: a 40pt outlined pill, white with a
// navy label, or navy with a butter label when selected.
export function FilterChip({ label, selected, onPress }: FilterChipProps) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected }}
      onPress={onPress}
      // 40pt tall in the artboard; the slop makes the touch target 44pt.
      hitSlop={2}
      style={({ pressed }) => [styles.chip, selected && styles.selected, pressed && styles.pressed]}
    >
      <Text style={[styles.label, selected && styles.selectedLabel]}>{label}</Text>
    </Pressable>
  )
}

const styles = StyleSheet.create({
  chip: {
    minHeight: 40,
    paddingHorizontal: space[3],
    justifyContent: 'center',
    borderWidth: lineWidth,
    borderColor: colors.navy,
    borderRadius: radius.pill,
    backgroundColor: colors.white,
  },
  selected: { backgroundColor: colors.navy },
  // The meta size at body-strong weight, as in the artboard.
  label: { ...type.meta, fontFamily: fonts.body600, color: colors.navy },
  selectedLabel: { color: colors.butter },
  pressed: { opacity: 0.7 },
})
