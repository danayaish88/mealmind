import type { ComponentType } from 'react'
import { Pressable, StyleSheet, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { colors, radius, space } from '@/theme'
import { BagIcon, HeartIcon, HomeIcon, PlusIcon, UserIcon } from './icons'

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
// The add button in the middle of the bar: a cream circle with a red ring and
// plus, a little taller than the bar so it stands out.
const ADD = 72
const ADD_RING = 3

/** How far the bar's bottom edge sits from the screen's bottom edge. */
export function useBottomBarOffset(): number {
  const insets = useSafeAreaInsets()
  return Math.max(BAR_BOTTOM, insets.bottom)
}

/** Space a screen leaves at the bottom of its content so the bar doesn't cover it. */
export function useBottomBarSpace(): number {
  return useBottomBarOffset() + BAR_HEIGHT + space[5]
}

interface BottomBarProps {
  /** The tab whose screen is showing; none on screens outside the tabs, such as a recipe. */
  active?: Tab
  onSelect?: (tab: Tab) => void
  /** Called by the add button in the middle of the bar. */
  onAdd?: () => void
}

// Component: Bottom bar. A floating red pill, 66pt tall, 28pt from the sides and
// 26pt from the bottom, with four cream icon tabs and an add button between
// Saved and Shopping list. The active tab is a 50pt cream circle with a navy
// icon (CLAUDE.md > Components; the add button is from the Home artboards).
export function BottomBar({ active, onSelect, onAdd }: BottomBarProps) {
  const bottom = useBottomBarOffset()
  return (
    <View
      accessibilityRole="tablist"
      style={[styles.bar, { bottom }]}
    >
      {tabs.map(({ id, label, Icon }, i) => {
        const selected = id === active
        const tab = (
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
        if (i !== 2) return tab
        return [
          <Pressable
            key="add"
            accessibilityRole="button"
            accessibilityLabel="Add a recipe"
            onPress={onAdd}
            style={({ pressed }) => [styles.add, pressed && styles.pressed]}
          >
            <PlusIcon color={colors.red} />
          </Pressable>,
          tab,
        ]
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
  add: {
    width: ADD,
    height: ADD,
    borderRadius: radius.pill,
    borderWidth: ADD_RING,
    borderColor: colors.red,
    backgroundColor: colors.cream,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.7 },
})
