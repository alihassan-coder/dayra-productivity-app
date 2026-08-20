# Dayra mobile

The Expo React Native client for Dayra. It talks only to the FastAPI server and
stores session tokens in the platform secure store. Provider keys and database
credentials never live here — anything bundled into the app ships to user
devices and can be read.

For the project overview and the server, see the [root README](../README.md).

## Stack

- **Expo SDK 54** with **React Native 0.81** and **React 19**
- **Expo Router 6** — screens are routed by file path
- **expo-audio** for recording, **expo-speech** for on-device speech
- **expo-secure-store** for tokens, **expo-notifications** for reminders
- TypeScript throughout, no UI framework — the design system is local

## Running it

```bash
cp .env.example .env
npm install --legacy-peer-deps
npx expo start
```

Set `EXPO_PUBLIC_API_URL` to an address the device can actually reach. On a
simulator, `http://localhost:8000` works. On a physical phone it does not —
`localhost` refers to the phone itself. Use your computer's LAN address instead:

```env
EXPO_PUBLIC_API_URL=http://192.168.1.42:8000
```

The server must also be started with `--host 0.0.0.0`, or it will only accept
connections from the machine it runs on.

`EXPO_PUBLIC_*` variables are inlined when the bundle is built, so restart Expo
after editing `.env`.

> `--legacy-peer-deps` is currently required: `expo-router` depends on web
> packages that expect `react-dom`, which this native-only app does not install.

### Commands

```bash
npm run android      # build and open on Android
npm run ios          # build and open on iOS
npm run typecheck    # tsc --noEmit
npm test             # node:test — app logic and design-token contrast
```

## Design system

Everything visual resolves to `constants/theme.ts`. Three rules hold it
together, and breaking one is what makes an interface look unconsidered:

1. **Depth is a surface ladder, never a shadow.** Panels step
   `canvas → surface → surfaceRaised → surfaceHigh`, separated by hairlines. In
   dark themes the canvas itself does the work of whitespace.
2. **One chromatic accent per theme.** It marks the primary action, the brand,
   and progress. Everything else is a warm neutral.
3. **Every value comes from a scale.** Spacing, radius, and type sizes are
   tokens. No arbitrary numbers in screen code.

Five themes ship — `light`, `dark`, `paper`, `midnight`, and `clay` — and users
pick one in Settings. `tests/contrast.test.mjs` asserts that every text and
surface pair in all five clears WCAG AA, and that each surface ladder stays
monotonic, so a palette edit cannot quietly break legibility.

Typography is Instrument Serif for the greeting and the focus title, Inter
everywhere else. React Native cannot synthesise weights from a custom family, so
each weight is a separate family name — set `fontFamily`, never `fontWeight`.

## Layout

```
app/            Screens (file-system routing)
  (auth)/         Welcome, login, register
  (tabs)/         Today, Tasks, Dayra, Goals, Insights
  tasks/ goals/ projects/ reviews/ settings/
  voice.tsx       Full-screen voice capture
components/
  ui/             Primitives: Surface, AppText, Button, TextField, States
  home/           Today-screen sections
  tasks/          Task row
constants/theme.ts   The design system
hooks/          Data fetching (useApiResource, useToday) and accessibility
providers/      Auth and theme context
services/       API client with token refresh, notification registration
utils/          Date formatting, validation, task helpers
```

`services/api.ts` transparently refreshes an expired access token and retries
the original request once. If the refresh also fails, it clears the session and
notifies the auth provider, which returns the user to the welcome screen.

## Device notes

- **Voice** needs microphone permission, requested on first use.
- **Notifications** are requested only when enabled in Settings.
- **Expo Go on Android cannot receive push notifications.** The app detects this
  and explains the limitation instead of failing; use a development build to
  test reminder delivery end to end.
