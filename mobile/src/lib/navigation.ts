import { router } from 'expo-router'

// After signing in or up: clear Welcome and the auth screens from the stack so
// Back doesn't return to them, then show Home.
export function goHome() {
  if (router.canDismiss()) router.dismissAll()
  router.replace('/home')
}
