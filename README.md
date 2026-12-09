# Habibi's flashcards

A simple flashcard trainer: flip a card, mark it as known or not yet, and keep going until every card is learned. The built-in deck is encrypted and opens with a password.

## Use it on a phone
1. Open the site link in Safari (iPhone) or Chrome (Android).
2. iPhone: tap **Share**, then **Add to Home Screen**. Android: tap the menu, then **Install app** or **Add to Home screen**.
3. Open it once while online and enter the password. After that it works without internet.

Progress is saved on each device.

## Files
- `index.html`: the whole app, including the fonts and the encrypted deck
- `sw.js`: keeps a copy on the device for offline use
- `manifest.webmanifest`, `icons/`: home-screen name and icon
- `build.py`: builds `index.html` and `sw.js` from the source page, which is kept outside this repository

Fonts: Climate Crisis and IBM Plex Mono, both under the SIL Open Font License.
