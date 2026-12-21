# Mixtape design system

Each mixtape has its own small design system: its own type, shape,
components and artwork, made for that mixtape. The pixel-art Christmas street
belongs to Advent 2026, and the next mixtape can look nothing like it. What
they share is small: the principles and voice below, a set of tokens, the
card that links to each mixtape, and the home page.

See them live, with the real CSS: what's shared at
<https://mixtape.ukuleletuesday.ie/design/>, Advent's at
<https://mixtape.ukuleletuesday.ie/advent-2026/design/>.

## Every mixtape

### Mixtape, not challenge

A mixtape is everyone's songs side by side. It's not a competition, and
anyone can send a song, whatever their level. In the UT community these have
long been called challenges and people still say that, but the pages say
"mixtape".

### Voice

Warm and playful, written like a friend in the group chat. Show the
organiser's announcements and the performers' notes word for word.

### Less is more

Start with what someone came to do. If they struggle, watch where it happens.
Check the size of the tap target, the contrast, the wording and the response
to a tap. Fix that part of the interaction first. A second way to do the same
thing takes space and gives people another choice to make.

### The main view is the reference

Anything that opens on top of a mixtape's main view, like an entry, belongs
to the same world. When the design page or this guide disagrees with the main
view, update the documentation to match the main view.

### Phones first

Most people arrive from the WhatsApp group, on a phone.

- On touch screens every control is at least 44 px. The ones people reach
  for most, such as play, close and next, get more.
- Closing an entry stops its playback.

### Motion

Under `prefers-reduced-motion` every animation stops or holds still, and the
page still shows everything people have found.

## What's shared

| What | Where |
| --- | --- |
| Tokens with the home page's values, the card's skeleton, the home page's look | `site/mixtape.css` |
| A mixtape's tokens, fonts and card | `site/<mixtape>/theme.css` |
| A mixtape's components | its own stylesheets (Advent: `advent.css`) |
| A mixtape's layout and signature interaction | `site/<mixtape>/index.html` |

### Tokens

Components use these, never raw colours. Each mixtape sets all of them in
its `theme.css`, scoped to `[data-theme="<mixtape>"]`:

| Token | Role |
| --- | --- |
| `--mx-bg`, `--mx-bg-2` | page background and the glow at its top |
| `--mx-text` | text on the background |
| `--mx-paper` | surfaces you read on, such as an entry |
| `--mx-ink` | text on paper |
| `--mx-accent` | headings, borders, highlights |
| `--mx-accent-shadow` | a drop under display headings, if the look has one |
| `--mx-primary`, `--mx-on-primary` | buttons and cards |
| `--mx-secondary`, `--mx-on-secondary` | a second colour, and text on it |
| `--mx-font-display`, `--mx-font-body` | short things (headings, labels, buttons) and anything people read |
| `--mx-radius`, `--mx-border` | corners, and the card's border |
| `--mx-shadow`, `--mx-shadow-pressed` | cards and buttons, at rest and pressed |

### The card

The home page links to each mixtape with a card that wears that mixtape's
look. The home page loads every `theme.css` and sets `data-theme` on each
card. A theme dresses its card on top of the skeleton in `mixtape.css`: its
type, its press, its thumbnail. Everything in a `theme.css` is scoped to
`[data-theme="<mixtape>"]`, or it restyles the home page.

The thumbnail is square, cropped from the mixtape's artwork, and set in
`theme.css` on `.mx-thumb`, not as a token: a relative `url()` inside a
custom property resolves against the stylesheet that uses it, not the one
that defines it.

### The home page

Plain on purpose: system fonts, midnight blue, cream and **UT gold** (the gold
and black of the ukulele logo), soft corners and soft shadows. The mixtapes'
cards are the colourful part. Its link preview and tab icon use no mixtape's
artwork.

### Adding a mixtape

1. Give it a folder, `site/<mixtape>/`, and design it from what the mixtape
   is about: its type, shape, components, signature artwork and signature
   interaction. Advent has doors to open and revisit. Another mixtape could
   have a jukebox, a cassette rack or a pot of gold.
2. In its `theme.css`, set every token, declare its fonts and dress its card,
   all scoped to `[data-theme="<mixtape>"]`.
3. Build its page on `../mixtape.css`, `theme.css` and its own stylesheets,
   and set `<html data-theme="<mixtape>">`. Borrow from Advent where it fits
   (the entry sheet, the player), restyled in the new look.
4. Give it a design page at `site/<mixtape>/design/`, built from its real
   stylesheets. Check contrast there: text on primary, on secondary and on
   paper.
5. Add its card, with `data-theme` and a `<link>` to its `theme.css`, to
   `site/index.html` and `site/design/index.html`.
6. Add its page and design page to the URLs in
   `.github/workflows/lighthouse.yml`.
7. Give it a link preview, for when it's pasted in WhatsApp: copy the `og:`
   and `twitter:` tags from the Advent page's `<head>` (absolute URLs), add a
   1200 × 630 card for it to `scripts/share-images.html`, made from its own
   look and artwork like its page, and its output file to
   `scripts/share-images.mjs`, then run `node scripts/share-images.mjs`
   (needs Playwright). Keep the JPEG under 300 KB, or WhatsApp skips it.
8. Write its section below.

## Advent 2026: 8-bit Christmas townhouse

A snowy pixel-art street at night: a row of timber-framed townhouses around a
clock tower, with 24 numbered doors. It's the paper advent calendar from
childhood, made as a video game.

**The calendar is the navigation.** If people miss today's door, make that
door easier to spot. If it's hard to tap, give it more room. Keep the whole
width of a phone for the street, even if the footer has to scroll. The doors
already let people find and replay songs. Keep playback inside the entry and
leave the street free of shortcut buttons, song lists and players.

### The 8-bit feel

- **Type: pixel fonts only.** Two of them, nothing smooth:
  - **Silkscreen** for short things: headings, labels, buttons, numbers. It's
    all caps and wide, so a long sentence in it is hard to read: if a label
    wraps, shorten it.
  - **Jersey 15** for anything people read: messages, performer notes,
    explanations. A readable pixel font, close to the numbers painted on the
    doors. It runs small, so body text starts at 19px.
  - Both come in one weight with no italic, so nothing is bold or italic in
    body text. Use colour, size or a Silkscreen label for emphasis instead.
- **Shape.** Corners are barely softened. No pills and no circles.
- **Depth.** Hard offset shadows with no blur. Blur is kept for real light
  sources: a glowing door, the dimmed backdrop behind an entry.
- **Press.** Buttons and cards shift into their shadow when tapped, like a
  console button.
- **Pixel art stays crisp.** Decoration comes from sprites or crops of the
  artwork, not emoji. Emoji are smooth OS drawings that change from phone to
  phone and break the illusion.
- **Pixel icons, not symbol characters.** `▶ ◀ × ↗ ♪ ★` turn into emoji on
  some phones. Use the `.mx-icon` set, drawn on a 7×7 grid in the text colour
  and sized in multiples of 7px.
- **No native controls on show.** Browser controls (round sliders, OS fonts)
  look different on every phone. Audio and video use the pixel player.
- **Motion** is springy and chunky: stepped animations, like the equaliser.
- **Palette.**

  | Token | Value | Name |
  | --- | --- | --- |
  | `--mx-bg`, `--mx-bg-2` | `#02144b` | midnight sky behind the heading and street |
  | `--mx-text`, `--mx-paper` | `#fbefd2` | snow |
  | `--mx-ink` | `#1b1410` | chimney soot |
  | `--mx-accent` | `#f6c453` | fairy-light gold |
  | `--mx-accent-shadow` | `#5a1010` | mulled wine |
  | `--mx-primary` | `#1f4d2b` | holly green |
  | `--mx-secondary` | `#9e1b22` | berry red |

### Components

- **Entry sheet**: what's behind the door, so it's made of the same street. A
  dark timber frame like the calendar's, a pixel snowdrift on its roof, fairy
  lights that chase in steps, a striped shop awning with a scalloped edge as
  the header, and a day badge that is one of the doors. Then the recording,
  links, message, performer note and Prev/Next. On phones it rises from the
  bottom, and Prev and Next split its foot, one under each thumb.
- **Pixel player**: a square play button, a segmented progress bar like a
  game's health bar with a square handle, and the time in the pixel font,
  in a card framed like a door. A video gets a dark screen with a big square
  play button over it while paused. Full screen takes the whole card, so the
  pixel controls come along.
- **Covers**: square pixel art in the palette, one bold subject on a plain
  background, no text. Behind a door it shows tiny and partly hidden by the
  open panel, like a picture behind a real door that's ajar, so it must still
  read as a blurry blob. Beside the audio player it's a record sleeve.
- **Footer**: short reading text, and links in the pixel font with a blocky
  underline. Keep link text short.

### Artwork

- One painting of the street, Jérémie's prototype. The sky above the
  mountains and rooftops is transparent, including inside the crescent moon,
  so the page's own starry sky runs unbroken from the heading to the skyline.
- On wide screens the buildings stand in a valley of mountains and woods that
  carries on to the edges of the screen, with a whole fir in front of the
  left corner. Phones show the painting alone.
- The cobbles and snow carry on below the street, under the footer.
- Gold pixel stars frame the Ukulele Tuesday name and year above the larger
  Advent Calendar title. Leave enough clear sky around the lettering to read
  both lines.
- The card thumbnail is door 24, the big double door with wreaths.
- Paint on the lossless master, `art/advent-2026/calendar.png`, then run
  `scripts/export-art`: every re-save of the served WebP loses detail.

### The doors

They behave like a paper calendar.

- Tapping a shut door swings it open on its left hinge and reveals the entry.
  With reduced motion, the entry shows at once.
- An open door stays ajar, showing a thumbnail of what's inside. Tapping it
  shows the entry again. Doors don't shut (tried in #5, dropped in #26: not
  everyone wants a to-listen list, and replaying a day shouldn't take two
  taps).
- Unopened rooms have dark panes with the toys still visible in silhouette.
  Opening a door lights its windows, and any lights that belong to it, and
  they stay warm on later visits.
- Earlier unopened doors have a faint, steady gold outline. Future doors are
  dimmed. Today's door sparkles and wears a TODAY badge, before and after
  it's opened.
- Tapping a locked door gives a playful toast instead of an error.
- On phones a door's tap area reaches into the wall around it, short of its
  neighbours, so a small painted door still takes a fingertip.

### Discoveries and ambient life

- The street changes quietly as more doors open, in any order and across
  visits, with no badges or announcements. Opening the same door again
  doesn't count twice. The snow, the stars, the snowman's jokes, the tower
  clock, the window cat, the candles and the fox and hare all wake up this
  way.
- One thing at a time: one star blinks, then the sky rests.
- Animation uses the painting's pixel grid and moves in steps, like a game.
- Snow drifts in front of the street and behind the text.
- Pause everything while an entry is open or the animation is off screen.
- Nothing covers the text, the doors or the footer's link, and the snowbank
  stays clear for the organiser's preview notice.
- With reduced motion, everything rests, but whatever has been found so far
  stays in view.

### Voice

"No peeking!", "Day 20 hasn't been posted yet. Check back soon!"

## Known gaps

- YouTube embeds still show YouTube's own player: it can't be restyled
  without the YouTube player API.
- The pixel player has no volume control: phones use their buttons, computers
  their system volume.
- The page scripts (entry sheet rendering, pixel player, toast) still live in
  the Advent page. Move what a second mixtape needs into a shared script then.
