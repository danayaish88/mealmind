import { Redirect, router, useLocalSearchParams } from 'expo-router'
import { useState } from 'react'
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { AddRecipeDialog } from '@/components/AddRecipeDialog'
import { BottomBar, useBottomBarSpace, type Tab } from '@/components/BottomBar'
import { Button } from '@/components/Button'
import { IconButton } from '@/components/IconButton'
import { CheckIcon, ChevronLeftIcon, ClockIcon, HeartIcon } from '@/components/icons'
import { TextLink } from '@/components/TextLink'
import type { SavedRecipe } from '@/lib/types'
import { groupByPart, ingredientQuantity, useRecipe } from '@/lib/useRecipe'
import { recipeMeta, recipeName, saveRecipeFromLink } from '@/lib/useSavedRecipes'
import { useSession } from '@/lib/useSession'
import { colors, fonts, lineWidth, minTouchTarget, radius, space, type } from '@/theme'

// The "Recipe" artboard (390 x 844) from the Crumbs design: back and save
// buttons, the title and meta line, an ingredient checklist, numbered steps
// the cook ticks off, and "Done, enjoy!".
const DESIGN_TOP = 56
const CHECKBOX = 26
const STEP_CIRCLE = minTouchTarget

export default function RecipeScreen() {
  const session = useSession()
  const insets = useSafeAreaInsets()
  const bottomSpace = useBottomBarSpace()
  const { id } = useLocalSearchParams<{ id: string }>()
  const recipe = useRecipe(id)
  const [adding, setAdding] = useState(false)

  if (session === undefined) return <View style={styles.screen} />
  if (session === null) return <Redirect href="/" />

  const paddingTop = Math.max(DESIGN_TOP, insets.top + space[1])

  function goHome() {
    if (router.canDismiss()) router.dismissTo('/home')
    else router.replace('/home')
  }

  function selectTab(tab: Tab) {
    if (tab === 'home') goHome()
    // TODO: Saved, Shopping list and Profile once those screens exist.
  }

  async function addRecipe(url: string) {
    await saveRecipeFromLink(url)
    // Home lists the new recipe at the top, saying "New recipe" until it's read.
    goHome()
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingTop, paddingBottom: bottomSpace }]}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={recipe.refreshing}
            onRefresh={recipe.reload}
            tintColor={colors.navy}
            colors={[colors.navy]}
            progressViewOffset={paddingTop}
          />
        }
      >
        <View style={styles.topRow}>
          <IconButton accessibilityLabel="Back" onPress={() => (router.canGoBack() ? router.back() : goHome())}>
            <ChevronLeftIcon color={colors.butter} />
          </IconButton>
          {recipe.status === 'ready' && (
            // Every recipe here is already saved: the heart marks a favourite.
            <IconButton
              accessibilityLabel="Favourite"
              selected={recipe.recipe.favorite}
              onPress={() => recipe.setFavorite(!recipe.recipe.favorite).catch(() => {})}
            >
              <HeartIcon color={colors.butter} filled={recipe.recipe.favorite} />
            </IconButton>
          )}
        </View>

        {recipe.status === 'ready' ? (
          <RecipeBody key={recipe.recipe.id} recipe={recipe.recipe} onDone={goHome} />
        ) : (
          <View style={styles.status}>
            {recipe.status === 'loading' ? (
              <Text style={type.meta}>Fetching your recipe…</Text>
            ) : recipe.status === 'missing' ? (
              <>
                <Text style={[type.meta, styles.statusText]} accessibilityRole="alert">
                  We couldn't find this recipe in your saved ones.
                </Text>
                <TextLink label="Back to home" onPress={goHome} />
              </>
            ) : (
              <Text style={[type.meta, styles.statusText]} accessibilityRole="alert">
                We couldn't load this recipe. Pull down to try again.
              </Text>
            )}
          </View>
        )}
      </ScrollView>

      <BottomBar onSelect={selectTab} onAdd={() => setAdding(true)} />
      <AddRecipeDialog visible={adding} onClose={() => setAdding(false)} onSubmit={addRecipe} />
    </View>
  )
}

function RecipeBody({ recipe, onDone }: { recipe: SavedRecipe; onDone: () => void }) {
  // Ticks are only for this visit: they reset when the cook leaves the screen.
  const [got, setGot] = useState<ReadonlySet<number>>(new Set())
  const [done, setDone] = useState<ReadonlySet<number>>(new Set())
  const toggle = (set: ReadonlySet<number>, i: number) => {
    const next = new Set(set)
    if (next.has(i)) next.delete(i)
    else next.add(i)
    return next
  }

  const { ingredients, steps } = recipe
  const meta = [recipeMeta(recipe), recipe.tag].filter(Boolean).join(' · ')
  // A recipe saved from a link is read in the background; until then (or if
  // its caption couldn't be read) there are no ingredients or steps.
  const unread = ingredients.length === 0 && steps.length === 0

  return (
    <>
      <Text style={styles.title} accessibilityRole="header">
        {recipeName(recipe)}
      </Text>
      <View style={styles.meta}>
        <ClockIcon color={colors.navyMuted} />
        <Text style={styles.metaText}>{meta}</Text>
      </View>

      {unread && (
        <Text style={[type.meta, styles.unread]}>
          {recipe.url
            ? "We're still reading this recipe from its post. Pull down to check again."
            : 'This recipe has no ingredients or steps yet.'}
        </Text>
      )}

      {ingredients.length > 0 && (
        <>
          <View style={styles.sectionHead}>
            <Text style={styles.sectionTitle} accessibilityRole="header">
              Ingredients
            </Text>
            <Text style={type.meta}>
              {got.size} of {ingredients.length} ready
            </Text>
          </View>
          <View style={styles.ingredients}>
            {groupByPart(ingredients).map((group, g) => (
              <View key={g}>
                {group.part ? <PartTitle part={group.part} /> : null}
                {group.items.map(({ item: ingredient, index: i }) => {
                  const checked = got.has(i)
                  const qty = ingredientQuantity(ingredient)
                  const name = capitalize(ingredient.name)
                  return (
                    <Pressable
                      key={i}
                      accessibilityRole="checkbox"
                      accessibilityState={{ checked }}
                      accessibilityLabel={qty ? `${name}, ${qty}` : name}
                      onPress={() => setGot((s) => toggle(s, i))}
                      style={({ pressed }) => [styles.ingredient, pressed && styles.pressed]}
                    >
                      <View style={[styles.checkbox, checked && styles.checkboxChecked]}>
                        {checked && <CheckIcon color={colors.butter} />}
                      </View>
                      <Text style={[styles.ingredientName, checked && styles.ingredientNameChecked]}>{name}</Text>
                      {qty ? <Text style={styles.quantity}>{qty}</Text> : null}
                    </Pressable>
                  )
                })}
              </View>
            ))}
          </View>
        </>
      )}

      {steps.length > 0 && (
        <>
          <View style={styles.sectionHead}>
            <Text style={styles.sectionTitle} accessibilityRole="header">
              Steps
            </Text>
            <Text style={type.meta}>
              {done.size} of {steps.length} done
            </Text>
          </View>
          {groupByPart(steps).map((group, g) => (
            <View key={g}>
              {group.part ? <PartTitle part={group.part} /> : null}
              <View style={styles.steps}>
                {group.items.map(({ item: { text }, index: i }) => {
                  const finished = done.has(i)
                  return (
                    <View key={i} style={styles.step}>
                      <Pressable
                        accessibilityRole="checkbox"
                        accessibilityState={{ checked: finished }}
                        accessibilityLabel={`Step ${i + 1}`}
                        accessibilityHint={finished ? undefined : 'Marks the step as done'}
                        onPress={() => setDone((s) => toggle(s, i))}
                        hitSlop={4}
                        style={({ pressed }) => [
                          styles.stepCircle,
                          finished && styles.stepCircleDone,
                          pressed && styles.pressed,
                        ]}
                      >
                        {finished ? (
                          <CheckIcon color={colors.butter} size={18} />
                        ) : (
                          <Text style={styles.stepNumber}>{i + 1}</Text>
                        )}
                      </Pressable>
                      <Text style={[styles.stepText, finished && styles.stepTextDone]}>{text}</Text>
                    </View>
                  )
                })}
              </View>
            </View>
          ))}
        </>
      )}

      <View style={styles.done}>
        <Button label="Done, enjoy!" onPress={onDone} />
      </View>
    </>
  )
}

// A heading for one part of the recipe, e.g. "Sauce", over its ingredients or steps.
function PartTitle({ part }: { part: string }) {
  return (
    <Text style={styles.partTitle} accessibilityRole="header">
      {part}
    </Text>
  )
}

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.white },
  content: { flexGrow: 1, paddingHorizontal: space[7] },
  topRow: { flexDirection: 'row', justifyContent: 'space-between' },
  title: { ...type.title, color: colors.navy, marginTop: space[7] },
  meta: { flexDirection: 'row', alignItems: 'center', gap: space[1], marginTop: 10 },
  // 15pt like body-strong, at regular weight, as in the artboard.
  metaText: { ...type.bodyStrong, fontFamily: fonts.body400, color: colors.navyMuted, flexShrink: 1 },
  unread: { marginTop: space[8] },
  sectionHead: {
    marginTop: space[8],
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    columnGap: space[2],
  },
  sectionTitle: { ...type.section, color: colors.navy },
  // The design system has no sub-heading, so this is the nearest style: body-strong in navy.
  partTitle: { ...type.bodyStrong, color: colors.navy, marginTop: space[5], marginBottom: space[1] },
  ingredients: { marginTop: 10 },
  ingredient: { flexDirection: 'row', alignItems: 'center', gap: space[3], minHeight: 54 },
  checkbox: {
    width: CHECKBOX,
    height: CHECKBOX,
    borderRadius: radius.pill,
    borderWidth: lineWidth,
    borderColor: colors.navy,
    backgroundColor: colors.white,
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkboxChecked: { backgroundColor: colors.red, borderColor: colors.red },
  ingredientName: { ...type.body, color: colors.navy, flex: 1 },
  ingredientNameChecked: { color: colors.navyMuted, textDecorationLine: 'line-through' },
  // 15pt as in the artboard and the Ingredient row preview.
  quantity: { ...type.body, fontSize: 15, color: colors.navyMuted, textAlign: 'right', maxWidth: '40%' },
  steps: { marginTop: space[3], gap: space[5] },
  step: { flexDirection: 'row', alignItems: 'flex-start', gap: space[3] },
  stepCircle: {
    width: STEP_CIRCLE,
    height: STEP_CIRCLE,
    borderRadius: radius.pill,
    borderWidth: lineWidth,
    borderColor: colors.navy,
    backgroundColor: colors.white,
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepCircleDone: { backgroundColor: colors.red, borderColor: colors.red },
  stepNumber: { ...type.section, fontSize: 18, lineHeight: 22, color: colors.navy },
  // The artboard sets steps in DM Sans 17pt at weight 500, which the app
  // doesn't load, so this is the regular weight at that size.
  stepText: {
    ...type.body,
    fontSize: 17,
    lineHeight: Math.round(17 * 1.45),
    color: colors.navy,
    flex: 1,
    paddingTop: 10,
  },
  stepTextDone: { color: colors.navyMuted },
  done: { marginTop: 36 },
  status: { flexGrow: 1, justifyContent: 'center', alignItems: 'center', gap: space[3], paddingHorizontal: space[5] },
  statusText: { textAlign: 'center' },
  pressed: { opacity: 0.85 },
})
