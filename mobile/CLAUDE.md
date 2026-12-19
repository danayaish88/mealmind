# Mobile app

## Conventions

- `src/theme.ts` holds the design tokens (`colors`, `fonts`, `space`, `radius`, `lineWidth`, `minTouchTarget`, `type`). Use them; never hard-code a colour, font or size that has a token. Each font weight is its own family (`fonts.display600`), so use the family for the weight instead of setting `fontWeight`.
- Draw doodles with `<Doodle name="pizza" … />` from `doodles.ts`. Add another doodle by copying its path from the design system's Doodles group; never draw one.
- Screen layouts follow the design artboards, which are 390 x 844 phone screens. Positions are in points; scale them down on narrower phones (see `app/index.tsx`) and respect the safe-area insets from `react-native-safe-area-context`. If a screen can be taller than a small phone, wrap it in a `ScrollView` so nothing overlaps.

## Gotchas

- **Env files:** mobile settings live in `mobile/.env.local` (see `.env.example`). Only `EXPO_PUBLIC_` variables reach the app, and they're built into it, so only public values go there: never the Supabase secret or service-role key. Declare new ones in `mobile/src/env.d.ts`. Restart `npx expo start` after changing them.
- **Adding libraries:** use `npx expo install <package>`, not `npm install`, so the version matches Expo SDK 58. Libraries with native code need a development build to run outside Expo Go; prefer ones Expo Go already includes. Pin `react`, `react-dom` and `react-native` to the exact versions Expo lists (`react-dom` is only there because Expo Router needs it).
- **TypeScript 6**, the version Expo SDK 58 expects (`npx expo install --check` flags anything else). Import from `@/…` for files in `mobile/src/` (configured in `tsconfig.json`).

## Design system: always use it for UI

The single source of truth for every screen, component and style is the **Crumbs design system**:
https://claude.ai/artifact/1XadrZM3iDBuJvWy3zkzF6

Before building or changing any UI:
1. Read the design system's `README.md` (the brand guide), then `tokens.json`, then the guidelines for any component you use (`components/<Name>/README.md`).
2. If you can't reach the link, use the rules below. Don't guess other values.
3. If something you need isn't covered, follow the closest existing pattern and say so in your summary. Don't invent new colours, fonts or styles.

## Colours

Use these tokens only (from `mobile/src/theme.ts`). Never hard-code another colour. In particular, **use no blue other than `navy`**.

| Token | Hex | Use |
| --- | --- | --- |
| `colors.navy` | #124E78 | All text, doodles and outlines. Cooking-mode background. |
| `colors.navyMuted` | #4C6F8C | Secondary text only (meta lines, quantities, counts). |
| `colors.red` | #9E1522 | The one action colour: primary buttons, bottom bar, checked boxes, wordmark. |
| `colors.butter` | #FFF3B0 | Text, icons and doodles on navy or red. Small highlights only. Never a large background. |
| `colors.cream` | #FFFBE8 | Soft surfaces: Welcome screen, cards, category circles, recipe panel, active tab. |
| `colors.white` | #FFFFFF | Default page background, input fields. |
| `colors.scrim` | #000000 | App-only, not in the design system: the dim behind a dialog, at 40% opacity. Never for text, shapes or a solid background. |

Rules:
- On light grounds, text is always navy. On red or navy, it's butter or cream.
- A cream shape on a white screen gets a 1.5pt navy border (`lineWidth`). Without it, cream disappears.
- Use at most one or two colours per screen besides navy and the background. Spend red on the single main action and the bottom bar.
- Navy screens (cooking mode) flip the scheme: navy background, butter text and doodles, butter buttons with navy text.

## Type

The ready-made styles are in `type` in `src/theme.ts` (sizes in points).

- **Fredoka** (display) for the wordmark, headlines, titles, section heads and button labels.
- **DM Sans** (body) for everything else.

## Spacing, shape, lines

- Spacing: 8, 12, 16, 24 (card padding), **28 (screen side margin)**, 32 (between sections).
- Corners: 32px on cards, 40px on the top of panels and sheets, fully round (999px) on buttons, inputs, bars and circles.
- One line weight: a **1.5pt navy** border.
- **No shadows and no gradients.** Separate things with an outline or a change of background.
- Touch targets are at least 44pt (`minTouchTarget`).
- Layout is airy: one hero idea per screen, generous space, nothing crammed.

## Doodles (illustration)

The app's illustrations are hand-drawn, single-colour food doodles. They're the owner's own art, traced to SVG, and live in the design system's **Doodles** asset group (the app's copies are in `mobile/src/components/doodles.ts`).

- Always one colour: navy on light backgrounds, butter on navy. Draw them with `<Doodle>`, which is navy by default; pass `color={colors.butter}` on navy screens.
- Use one doodle per card, category or cooking step. Around a hero, scatter a few, rotated by -20° to 20°.
- Never put a doodle over text. Never add shadows, gradients or extra colours.
- **Don't draw new doodles or use other illustrations.** If a screen needs one that doesn't exist, use the closest existing doodle and flag it.
- UI icons (home, heart, bag, user, arrows, check) are simple line icons: 24px grid, 2px stroke, round caps, in the same colour as the text.

## Components

Reuse these patterns. Follow each one's guidelines in the design system.

- **Button:** full-width red pill, 62px tall, Fredoka 20px label in cream, optional trailing arrow. One per screen. The secondary action is a navy text link below it. On navy screens, use a butter button with a navy label.
- **Icon button:** 48px navy circle with a butter icon (back, save). In cards, a 50px red circle with a cream arrow. Always set `accessibilityLabel`.
- **Search field:** white pill, 54px tall, 1.5px navy outline, search icon, and an `accessibilityLabel` on the input in place of a visible label.
- **Recipe card:** cream, 32px corners, navy outline on white pages. Contains an eyebrow, a card title, a meta line and a red arrow button, with a big doodle bleeding off the bottom-right corner. The whole card is one `Pressable`.
- **Category circle:** 68px cream circle with a navy outline and one doodle, with a caption label under it. Shown four in a row.
- **Bottom bar:** floating red pill, 66px tall, 28px from the sides and 26px from the bottom. Four tabs: Home, Saved, Shopping list, Profile. Icons are cream. The active tab is a 50px cream circle with a navy icon, and `accessibilityState={{ selected: true }}`.
- **Ingredient row:** at least 54px tall. A 26px round checkbox (navy outline on white) that fills red with a butter tick when checked, the name (struck through in navy-muted when checked) and the quantity in navy-muted.
- **Servings stepper:** a 44px outlined white minus button and a 44px solid navy plus button with a butter icon, around a Fredoka 22px number. Changing it rescales ingredient quantities.

## Voice and copy

Warm, short and a little playful, like a friend in the kitchen. Use sentence case. Speak to the cook ("What are we cooking today?", "Peek after six minutes.", "Done, enjoy!"). Tips are one short sentence. No jargon, no emoji, and no piles of exclamation marks.

## Accessibility

- Text contrast is at least 4.5:1. The token pairings above already pass, so don't pair navy-muted with anything but white or cream.
- Every control is a `Pressable` with an `accessibilityRole` (`button`, `link`, `checkbox`…). Icon-only controls need an `accessibilityLabel`; checkboxes and tabs set `accessibilityState`. Screen titles get `accessibilityRole="header"`. `<Doodle>` is already hidden from screen readers.
- Respect the phone's Reduce Motion setting with `useReducedMotion()`. The only motion in Crumbs is a gentle bob on hero doodles.
- Let text scale with the phone's text-size setting (don't set `allowFontScaling={false}`), and check that screens still fit, scrolling if needed.
