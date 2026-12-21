import { Redirect, router } from 'expo-router'
import { useRef, useState } from 'react'
import {
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  useWindowDimensions,
  View,
  type ScrollViewInstance,
} from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { AddRecipeDialog } from '@/components/AddRecipeDialog'
import { BottomBar, useBottomBarSpace, type Tab } from '@/components/BottomBar'
import { CategoryCircle } from '@/components/CategoryCircle'
import { Doodle, doodleAspect } from '@/components/Doodle'
import type { DoodleName } from '@/components/doodles'
import { FilterChip } from '@/components/FilterChip'
import { RecipeRow } from '@/components/RecipeRow'
import { SearchField } from '@/components/SearchField'
import { recipeMeta, recipeName, saveRecipeFromLink, useSavedRecipes } from '@/lib/useSavedRecipes'
import { useSession } from '@/lib/useSession'
import { colors, fonts, space, type } from '@/theme'

// The "Home" artboard (390 x 844) from the Crumbs design. Doodle positions are
// in its points and scale down on narrower phones.
const DESIGN_WIDTH = 390
const DESIGN_TOP = 64

const doodles: { name: DoodleName; top: number; left: number; width: number; height: number; rotate: number }[] = [
  { name: 'lemon', top: 70, left: 306, width: 50, height: 61, rotate: 14 },
  { name: 'herbs', top: 140, left: 290, width: 70, height: 47, rotate: -20 },
]

const categories: { label: string; doodle: DoodleName; doodleWidth: number }[] = [
  { label: 'Pizza', doodle: 'pizza', doodleWidth: 42 },
  { label: 'Seafood', doodle: 'fish', doodleWidth: 50 },
  { label: 'Veggie', doodle: 'tomato', doodleWidth: 44 },
  { label: 'Snacks', doodle: 'oliveSkewer', doodleWidth: 46 },
]

const ALL = 'All'

export default function Home() {
  const session = useSession()
  const insets = useSafeAreaInsets()
  const { width } = useWindowDimensions()
  const bottomSpace = useBottomBarSpace()
  const scrollRef = useRef<ScrollViewInstance>(null)
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState(ALL)
  const [adding, setAdding] = useState(false)
  const saved = useSavedRecipes()

  // Still reading the saved session.
  if (session === undefined) return <View style={styles.screen} />
  if (session === null) return <Redirect href="/" />

  const name = (session.user.user_metadata as { name?: unknown }).name
  const firstName = typeof name === 'string' ? name.trim().split(/\s+/)[0] : undefined

  const scale = Math.min(1, width / DESIGN_WIDTH)
  const paddingTop = Math.max(DESIGN_TOP, insets.top + space[1])
  // Keep the headline clear of the doodles on the right.
  const headlineWidth = Math.min(250, Math.min(...doodles.map((d) => d.left)) * scale - space[7] - space[2])

  const recipes = saved.status === 'ready' ? saved.recipes : []
  // One chip per tag the cook has saved, so no filter comes up empty.
  // A recipe still being read has no tag yet, so it only shows under All.
  const tags = [...new Set(recipes.map((r) => r.tag).filter(Boolean))].sort((a, b) => a.localeCompare(b))
  const filters = [ALL, ...tags]
  // If the chosen tag's last recipe was unsaved, fall back to All.
  const active = tags.includes(filter) ? filter : ALL
  const shown = active === ALL ? recipes : recipes.filter((r) => r.tag === active)
  const ready = saved.status === 'ready'
  const empty = ready && recipes.length === 0
  const count = active === ALL ? `${shown.length} saved` : `${shown.length} of ${recipes.length}`

  function selectTab(tab: Tab) {
    if (tab === 'home') scrollRef.current?.scrollTo({ y: 0, animated: true })
    // TODO: Saved, Shopping list and Profile once those screens exist.
  }

  async function addRecipe(url: string) {
    await saveRecipeFromLink(url)
    // Show the new recipe at the top of the list; it says "New recipe" until
    // its caption has been read.
    setFilter(ALL)
    scrollRef.current?.scrollTo({ y: 0, animated: false })
    saved.reload()
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        ref={scrollRef}
        contentContainerStyle={[styles.content, { paddingTop, paddingBottom: bottomSpace }]}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="on-drag"
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={saved.refreshing}
            onRefresh={saved.reload}
            tintColor={colors.navy}
            colors={[colors.navy]}
            progressViewOffset={paddingTop}
          />
        }
      >
        {/* Until the recipes arrive, show only the loading or error message. */}
        {!ready && (
          <View style={styles.status}>
            {saved.status === 'loading' ? (
              <Text style={type.meta}>Fetching your recipes…</Text>
            ) : (
              <Text style={[type.meta, styles.statusText]} accessibilityRole="alert">
                We couldn't load your recipes. Pull down to try again.
              </Text>
            )}
          </View>
        )}

        {/* The "Home, nothing saved" artboard drops the header doodles. */}
        {ready &&
          !empty &&
          doodles.map((d) => (
            <Doodle
              key={d.name}
              name={d.name}
              width={d.width * scale}
              height={d.height * scale}
              style={{
                position: 'absolute',
                top: d.top + (paddingTop - DESIGN_TOP),
                left: d.left * scale,
                transform: [{ rotate: `${d.rotate}deg` }],
              }}
            />
          ))}

        {ready && (
          <>
            <Text style={styles.greeting}>{firstName ? `Hi ${firstName}` : 'Hi there'}</Text>
            <Text style={[styles.headline, { maxWidth: headlineWidth }]} accessibilityRole="header">
              What are we cooking today?
            </Text>
          </>
        )}

        {ready && !empty && (
          <>
            <Text style={[styles.sectionHead, styles.moodHead]} accessibilityRole="header">
              Cook by mood
            </Text>
            <View style={styles.categories}>
              {categories.map((c) => (
                // TODO: open the category once recipes exist.
                <CategoryCircle key={c.label} {...c} />
              ))}
            </View>

            <View style={styles.search}>
              <SearchField
                accessibilityLabel="Search recipes"
                value={query}
                onChangeText={setQuery}
                // TODO: search once the backend has recipes.
              />
            </View>

            <View style={styles.savedHead}>
              <Text style={styles.sectionHead} accessibilityRole="header">
                Saved recipes
              </Text>
              <Text style={type.meta}>{count}</Text>
            </View>
          </>
        )}

        {recipes.length > 0 && (
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            accessibilityLabel="Filter saved recipes"
            // Let the chips run to the screen edges, starting at the side margin.
            style={styles.filters}
            contentContainerStyle={styles.filtersContent}
          >
            {filters.map((label) => (
              <FilterChip key={label} label={label} selected={label === active} onPress={() => setFilter(label)} />
            ))}
          </ScrollView>
        )}

        {/* The "Home, nothing saved" artboard: centred in the space below the headline. */}
        {empty && (
          <View style={styles.empty}>
            <Doodle name="cookAndPlate" width={150} height={150 / doodleAspect('cookAndPlate')} />
            <Text style={styles.emptyTitle}>No saved recipes yet</Text>
            <Text style={styles.emptyText}>Share any recipe from TikTok or Instagram.</Text>
          </View>
        )}

        {shown.length > 0 && (
          <View style={styles.list}>
            {shown.map((r) => (
              <RecipeRow
                key={r.id}
                name={recipeName(r)}
                tag={r.tag}
                meta={recipeMeta(r)}
                onPress={() => router.push({ pathname: '/recipe/[id]', params: { id: String(r.id) } })}
              />
            ))}
          </View>
        )}
      </ScrollView>

      <BottomBar active="home" onSelect={selectTab} onAdd={() => setAdding(true)} />
      <AddRecipeDialog visible={adding} onClose={() => setAdding(false)} onSubmit={addRecipe} />
    </View>
  )
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.white },
  content: { flexGrow: 1, paddingHorizontal: space[7] },
  greeting: { ...type.bodyStrong, color: colors.red },
  headline: { ...type.headline, color: colors.navy, marginTop: 6 },
  sectionHead: { ...type.section, color: colors.navy },
  moodHead: { marginTop: space[7] },
  categories: { flexDirection: 'row', gap: space[1], marginTop: space[3] },
  search: { marginTop: space[5] },
  savedHead: {
    marginTop: space[7],
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    columnGap: space[2],
  },
  // A ScrollView grows to fill spare height by default, which stretched the
  // chips when a filter made the list short. Keep the row its own height.
  filters: { flexGrow: 0, marginTop: space[2], marginHorizontal: -space[7] },
  filtersContent: { alignItems: 'center', gap: space[1], paddingHorizontal: space[7] },
  // Centred in the screen while the recipes load.
  status: { flexGrow: 1, justifyContent: 'center', alignItems: 'center', paddingHorizontal: space[5] },
  statusText: { textAlign: 'center' },
  list: { marginTop: space[2], gap: space[2] },
  empty: {
    flexGrow: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: space[5],
    paddingVertical: space[3],
  },
  emptyTitle: { ...type.section, color: colors.navy, textAlign: 'center', marginTop: 10 },
  // 15pt like body-strong, at regular weight, as in the artboard.
  emptyText: {
    ...type.bodyStrong,
    fontFamily: fonts.body400,
    color: colors.navyMuted,
    textAlign: 'center',
    marginTop: 6,
    maxWidth: 250,
  },
})
