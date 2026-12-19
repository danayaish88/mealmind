import { Pressable, StyleSheet, Text, View } from 'react-native'
import { colors, lineWidth, radius, space, type } from '@/theme'
import { ArrowIcon } from './ArrowIcon'

interface RecipeRowProps {
  name: string
  /** e.g. "Chicken"; "" hides it */
  tag: string
  /** e.g. "35 min · Easy" */
  meta: string
  onPress?: () => void
}

const ARROW = 44

// A saved recipe in the Home list: a cream pill-cornered row with a navy
// outline, the recipe name, a navy tag and a meta line, and a red arrow.
// The whole row is one Pressable.
export function RecipeRow({ name, tag, meta, onPress }: RecipeRowProps) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={[name, tag, meta.replace(' · ', ', ')].filter(Boolean).join(', ')}
      accessibilityHint="Opens the recipe"
      onPress={onPress}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={styles.text}>
        <Text style={styles.name}>{name}</Text>
        <View style={styles.details}>
          {tag ? <Text style={styles.tag}>{tag}</Text> : null}
          <Text style={type.meta}>{meta}</Text>
        </View>
      </View>
      <View style={styles.arrow}>
        <ArrowIcon color={colors.cream} size={20} />
      </View>
    </Pressable>
  )
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
    paddingVertical: space[3],
    paddingRight: space[3],
    paddingLeft: 22,
    borderWidth: lineWidth,
    borderColor: colors.navy,
    borderRadius: radius.lg,
    backgroundColor: colors.cream,
  },
  text: { flex: 1, minWidth: 0, gap: space[1] },
  // Fredoka 600 at 18pt, as in the artboard: the section style one size down.
  name: { ...type.section, fontSize: 18, lineHeight: Math.round(18 * 1.2), color: colors.navy },
  details: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 10 },
  // The eyebrow's font and size, in sentence case with tighter spacing.
  tag: {
    ...type.eyebrow,
    textTransform: 'none',
    letterSpacing: 12 * 0.04,
    color: colors.butter,
    backgroundColor: colors.navy,
    borderRadius: radius.pill,
    overflow: 'hidden',
    paddingVertical: 4,
    paddingHorizontal: 10,
  },
  arrow: {
    width: ARROW,
    height: ARROW,
    borderRadius: radius.pill,
    backgroundColor: colors.red,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.85 },
})
