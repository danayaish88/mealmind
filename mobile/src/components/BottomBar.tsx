import type { ComponentType } from 'react'
import { Pressable, StyleSheet, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { colors, radius, space } from '@/theme'
import { BagIcon, HeartIcon, HomeIcon, UserIcon } from './icons'

export type Tab = 'home' | 'saved' | 'shopping' | 'profile'

const tabs: { id: Tab; label: string; Icon: ComponentType<{ color: string }> }[] = [
  { id: 'home', label: 'Home', Icon: HomeIcon },
  { id: 'saved', label: 'Saved', Icon: HeartIcon },
  { id: 'shopping', label: 'Shopping list', Icon: BagIcon },
  { id: 'profile', label: 'Profile', Icon: UserIcon },
]

export const BAR_HEIGHT = 66
const BAR_BOTTOM = 26
const TAB = 50

/** Space a screen leaves at the bottom of its content so the bar doesn't cover it. */
export function useBottomBarSpace(): number {
  const insets = useSafeAreaInsets()
  return Math.max(BAR_BOTTOM, insets.bottom) + BAR_HEIGHT + space[5]
}

interface BottomBarProps {
  active: Tab
  onSelect?: (tab: Tab) => void
}

// Component: Bottom bar. A floating red pill, 66pt tall, 28pt from the sides and
// 26pt from the bottom, with four cream icon tabs. The active tab is a 50pt
// cream circle with a navy icon (CLAUDE.md > Components).
export function BottomBar({ active, onSelect }: BottomBarProps) {
  const insets = useSafeAreaInsets()
  return (
    <View
      accessibilityRole="tablist"
      style={[styles.bar, { bottom: Math.max(BAR_BOTTOM, insets.bottom) }]}
    >
      {tabs.map(({ id, label, Icon }) => {
        const selected = id === active
        return (
          <Pressable
            key={id}
            accessibilityRole="tab"
            accessibilityLabel={label}
            accessibilityState={{ selected }}
            onPress={() => onSelect?.(id)}
            style={({ pressed }) => [styles.tab, selected && styles.selected, pressed && styles.pressed]}
          >
            <Icon color={selected ? colors.navy : colors.cream} />
          </Pressable>
        )
      })}
    </View>
  )
}

const styles = StyleSheet.create({
  bar: {
    position: 'absolute',
    left: space[7],
    right: space[7],
    height: BAR_HEIGHT,
    paddingHorizontal: space[2],
    borderRadius: radius.pill,
    backgroundColor: colors.red,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  tab: {
    width: TAB,
    height: TAB,
    borderRadius: radius.pill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  selected: { backgroundColor: colors.cream },
  pressed: { opacity: 0.7 },
})
