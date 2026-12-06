import { useEffect, useState } from 'react'
import { Animated, Easing, ScrollView, StyleSheet, Text, useWindowDimensions, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { Button } from '@/components/Button'
import { Doodle } from '@/components/Doodle'
import type { DoodleName } from '@/components/doodles'
import { TextLink } from '@/components/TextLink'
import { useReducedMotion } from '@/lib/useReducedMotion'
import { colors, space, type } from '@/theme'

// The "Welcome" artboard is a 390 x 844 phone screen. Doodle positions are in
// its points and scale down on narrower phones.
const DESIGN_WIDTH = 390
const DOODLE_FIELD_HEIGHT = 446

interface PlacedDoodle {
  name: DoodleName
  top: number
  left: number
  width: number
  height: number
  rotate: number
}

const scattered: PlacedDoodle[] = [
  { name: 'tomato', top: 70, left: 30, width: 78, height: 57, rotate: -10 },
  { name: 'lemon', top: 58, left: 302, width: 56, height: 68, rotate: 10 },
  { name: 'herbs', top: 112, left: 150, width: 92, height: 62, rotate: -8 },
  { name: 'oliveSkewer', top: 186, left: 18, width: 104, height: 80, rotate: 0 },
  { name: 'baguette', top: 176, left: 222, width: 150, height: 43, rotate: -16 },
  { name: 'chili', top: 292, left: 342, width: 30, height: 131, rotate: 18 },
  { name: 'lemonSlice', top: 334, left: 34, width: 58, height: 57, rotate: 0 },
]
const hero = { top: 232, left: 108, width: 174, height: 170 }

// The hero doodle's gentle bob: up 6pt and back every 4s. Off with Reduce motion.
function useBob(): Animated.Value {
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

export default function Welcome() {
  const { width } = useWindowDimensions()
  const insets = useSafeAreaInsets()
  const bob = useBob()
  const scale = Math.min(1, width / DESIGN_WIDTH)
  const fieldWidth = DESIGN_WIDTH * scale

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      bounces={false}
      showsVerticalScrollIndicator={false}
    >
      {/* On a tall phone, half the spare height goes above the doodles. */}
      <View style={styles.spacer} />

      <View style={[styles.field, { width: fieldWidth, height: DOODLE_FIELD_HEIGHT * scale }]}>
        {scattered.map((d) => (
          <Doodle
            key={d.name}
            name={d.name}
            width={d.width * scale}
            height={d.height * scale}
            style={{
              position: 'absolute',
              top: d.top * scale,
              left: d.left * scale,
              transform: [{ rotate: `${d.rotate}deg` }],
            }}
          />
        ))}
        <Animated.View
          style={{
            position: 'absolute',
            top: hero.top * scale,
            left: hero.left * scale,
            transform: [{ translateY: bob }],
          }}
        >
          <Doodle name="pizza" width={hero.width * scale} height={hero.height * scale} />
        </Animated.View>
      </View>

      <View style={styles.intro}>
        <Text style={styles.wordmark} accessibilityRole="header">
          crumbs
        </Text>
        <Text style={styles.lead}>
          Little recipes, big flavour.{'\n'}Cooking, but make it fun.
        </Text>
      </View>

      {/* The other half of the spare height, so the button stays at the bottom. */}
      <View style={styles.spacer} />

      {/* 56pt from the bottom, as in the artboard, and clear of the home indicator. */}
      <View style={[styles.actions, { paddingBottom: Math.max(56, insets.bottom + space[3]) - 11 }]}>
        <Button label="Let's cook" arrow />
        <TextLink label="I already have an account" />
      </View>
    </ScrollView>
  )
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.cream },
  content: { flexGrow: 1, alignItems: 'center' },
  field: { position: 'relative' },
  intro: { alignItems: 'center', gap: 10, paddingHorizontal: 40 },
  wordmark: { ...type.wordmark, color: colors.red, textAlign: 'center' },
  lead: { ...type.lead, color: colors.navy, textAlign: 'center' },
  spacer: { flexGrow: 1 },
  // On short phones the screen scrolls instead of overlapping the text.
  actions: {
    alignSelf: 'stretch',
    alignItems: 'center',
    paddingTop: space[8],
    paddingHorizontal: 32,
    // 18pt between the button and the link text; the link's 44pt touch target adds the rest.
    gap: 7,
  },
})
