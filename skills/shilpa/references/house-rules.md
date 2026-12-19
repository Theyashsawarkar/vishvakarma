# The house rules, in full

The user's global instructions name each rule in a line; this is the detail.
Projects in shilpa.toml's `ours` follow all of it; products and clients'
projects follow the ones marked **every project**.

## Spatial (ours)

Graphite glass that floats, very round, where you are shown by brighter glass
or a near-white pill, no glows. Colour only where it means something: red
danger, green done, yellow waiting, peach what to look for. Forms open
read-only, so stray typing changes nothing (Enter starts an edit).

## Navigation and buttons (every site and web app)

- A **website's** navigation is a floating dock at the **bottom**: icon tabs;
  the page you're on named in a near-white pill; a hovered icon slides its
  name out to its exact width (a `0fr → 1fr` grid or a measured width, never
  a guessed max-width) after ~200 ms of rest, closing ~140 ms after the
  pointer leaves; one gliding tinted lens follows the pointer (a critically
  damped spring in fixed 1/120 s steps); slow-in slow-out motion,
  `cubic-bezier(.65,0,.35,1)` at 1 s (colours .8 s). Buttons are its pills
  and spheres.
- A **dashboard or admin app** with many pages keeps the classic left pane:
  a bottom dock over a dense app looked wrong.
- Copy the dock's CSS and `glide()` from the house standard (`standard` in
  shilpa.toml), never redraw them.
- Inside the page, glass is tinted, never live-blurred, and the background
  never animates under blur: only what floats over content (dock, menus,
  dialogs) uses `backdrop-filter`, or Firefox/Zen flickers.

## Every corner is rounded (every project)

Frames, cards, bubbles, popups, buttons, progress bars and boxes. In a
terminal `╭╮╰╯`, even beside heavy lines (`━┃`); never `┌┐└┘` or `┏┓┗┛`. In
CSS a visible corner never has `border-radius: 0`. Only what can't be rounded
is exempt: fullscreen windows, tmux's own pane borders.

## A caret only where you can type (every project)

The blinking caret appears only in a real field (input, textarea, select,
contenteditable), even with caret browsing (F7) on or after a click.

```css
html { caret-color: transparent }
input, textarea, select, [contenteditable]:not([contenteditable="false"]) { caret-color: auto }
```

Interface parts get `user-select: none` with the arrow (the hand on what's
clickable); the I-beam only over text meant to be read and copied. In
screenshots and demo videos too: a read-only terminal or editor shows no
cursor (Neovim: `hi Cursor blend=100`, `set nocursorline`).

## Phone apps: true dark, with a light mode (every project)

Dark is the default and *true* dark: the page is `#000000` (an OLED turns
those pixels off), panels and cards rise from it in the app's own dark
shades, never a grey or tinted near-black page. Light mode follows the
phone's setting and is soft: a warm off-white page (parchment, not `#fff`),
panels a step brighter, dark ink, the meaning colours deepened to keep 4.5:1.
One palette per mode, nothing hard-coded for one mode; splash, status bar and
Android window match the mode. Check both on a device or emulator.

## Search and sort on every list (every project, the API too)

A case-insensitive search bar (several words in any order, a clear button, an
empty state naming the search) over the fields agreed for that page (by
default the item's name and its owner's name); sorting with the usual options
(newest, oldest, name A–Z / Z–A, plus what fits the data), the current sort
visible, a stable tie-break; filters that combine with both. On the server
when the list is paginated; client-side only when the whole list is loaded.
Test search, sort and their combination.

## Pickers and a way back (every project)

No native date inputs or browser validation bubbles: a custom picker with
shortcuts. Every state shows its actions (apply, discard, cancel, undo);
edits are drafts until confirmed.
