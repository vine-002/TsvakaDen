# TsvakaDen mobile app (iOS + Android wrapper)

This uses [Capacitor](https://capacitorjs.com) to wrap the live TsvakaDen
website in a native app shell — same site, but installable from the App
Store / Play Store, with its own icon and splash screen. It's not a
from-scratch rewrite: the app just opens your deployed Render site inside a
native WebView.

## 1. One-time setup (do this in GitHub Codespaces — it has real internet
   access, unlike building on a phone directly)

```
cd mobile
npm install
```

## 2. Point it at your live site

Edit `capacitor.config.json` and replace the placeholder URL with your real
Render domain (or custom domain once you have one):

```json
"server": { "url": "https://tsvakaden.onrender.com", "cleartext": false }
```

## 3. Generate all icon/splash sizes automatically

`assets/icon.png` (1024×1024) and `assets/splash.png` (2732×2732) are
already in this folder, built from the app's existing icon. Generate every
platform-specific size from them:

```
npx @capacitor/assets generate
```

## 4. Add the native platforms

```
npx cap add ios
npx cap add android
npx cap sync
```

This creates `ios/` and `android/` folders — full native Xcode / Android
Studio projects.

## 5. The part that actually needs a Mac (or the cloud) for iOS

This is the one hard limit: **Apple requires Xcode to build and sign an iOS
app, and Xcode only runs on macOS.** There's no way around this from a
phone or from Codespaces (Linux) alone. Two realistic options:

- **You get access to a Mac** (borrow one, Mac in the cloud, etc.) — open
  `ios/App/App.xcworkspace` in Xcode, sign in with your Apple Developer
  account ($99/year), and Archive → Upload to App Store Connect.
- **Cloud build service** (recommended if you're phone-only) — services
  like [Codemagic](https://codemagic.io) or [Ionic Appflow](https://ionic.io/appflow)
  build, sign, and can even submit both the iOS and Android builds for you,
  triggered from a web dashboard. Codemagic has a free tier and everything
  is driven from your GitHub repo + their website, so it works fine from a
  phone browser. You'll still need an Apple Developer account ($99/year) —
  that's an Apple requirement, not something any tool can skip.

## 6. Android is easier

Android doesn't require a Mac. You can build it with Android Studio on any
OS, or via the same cloud service above. You'll need a one-time $25 Google
Play Developer account fee.

## Updating the app later

Because the app just loads your live website, most changes (new features,
bug fixes, design tweaks) **don't need a new app store submission at all**
— push to Render and everyone's app updates instantly. You'd only need to
rebuild/resubmit for things like a new app icon, permissions, or adding a
native-only feature (push notifications, etc.).
