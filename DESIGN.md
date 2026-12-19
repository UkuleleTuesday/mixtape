# Mixtape design system

Every UT Mixtape page shares one **brand layer** and each mixtape wears its own
**theme**. The idea: someone opening the Paddy's Day mixtape after the Advent
calendar should feel it's the same thing in a new outfit.

This file says how the mixtapes look and feel and why. Tuning, such as
how many doors unlock each surprise, lives in the code: don't copy it here.

See it live, with the real CSS, at
<https://ukuleletuesday.github.io/mixtape/design/>.

## Less is more

Start with what someone came to do. If they struggle, watch where it happens.
Check the size of the tap target, the contrast, the wording and the response
to a tap. Fix that part of the interaction first. A second way to do the same
thing takes space and gives people another choice to make.

For Advent, **the calendar is the navigation**. If people miss today's door,
make that door easier to spot. If it's hard to tap, give it more room. Keep
the whole width of a phone for the street, even if the footer has to scroll.
The doors already let people find and replay songs. Keep playback inside the
entry and leave the street free of shortcut buttons, song lists and players.

**The mixtape's main view is the reference.** The entry sheet should look like
it belongs to the same street, down to its timber frame, snow and lights.
When the design page or this guide disagrees with the main view, update the
documentation to match the main view.

| Layer | File | Changes per mixtape? |
| --- | --- | --- |
| Brand | `site/mixtape.css` | No |
| Theme | `site/<mixtape>/theme.css` | Yes: palette, artwork, thumbnail |
| Page | `site/<mixtape>/index.html` | Yes: its own layout and signature interaction |

## Brand: the 8-bit feel

What stays the same across every mixtape:

- **Type: pixel fonts only.** Two of them, nothing smooth:
  - **Silkscreen** for short things: headings, labels, buttons, numbers. It's
    all caps and wide, so a long sentence in it is hard to read: if a label
    wraps, shorten it.
  - **Jersey 15** for anything people read: messages, performer notes,
    explanations. A readable pixel font, close to the numbers painted on the
    calendar doors. It runs small, so body text starts at 19px.
  - Both come in one weight with no italic, so nothing is bold or italic in
    body text (`font-synthesis: none` stops browsers faking it). Use colour,
    size or a Silkscreen label for emphasis instead.
- **Shape.** Corners are barely softened (`--mx-radius`, 3px). No pills and no
  circles.
- **Depth.** Hard offset shadows with no blur (`--mx-shadow`). Blur is kept for
  real light sources: a glowing door, the dimmed backdrop behind a sheet.
- **Press.** Buttons and cards shift into their shadow when tapped, like a
  console button.
- **Pixel art stays crisp** (`image-rendering: pixelated`). Decoration comes
  from sprites or crops of the theme's artwork, not emoji. Emoji are smooth OS
  drawings that change from phone to phone and break the illusion.
- **Pixel icons, not symbol characters.** `▶ ◀ × ↗ ♪ ★` turn into emoji on
  some phones. Use `<i class="mx-icon mx-icon--play">` (also `--prev`,
  `--pause`, `--close`, `--note`, `--star`, `--out`, `--full`, `--share`): drawn on a 7×7 grid, in
  the text colour, sized in multiples of 7px.
- **No native controls on show.** Browser controls (round sliders, OS fonts)
  look different on every phone. Audio and video use the pixel player instead.
- **Motion** is springy (`--mx-bounce`) and chunky (stepped animations, like
  the equaliser). Everything stops under `prefers-reduced-motion`.
- **Tokens only.** Components use `--mx-*` variables, never raw colours, so any
  theme restyles them.
- **Voice.** Warm and playful, written like a friend in the group chat: "No
  peeking! Door 20 opens on 20 December."

Shared components (all in `mixtape.css`): title, button (`.mx-btn`,
`.nav-btn`), icon button (`.icon-btn`, holds an `.mx-icon`), pixel icons
(`.mx-icon`), card (`.mx-card` with `.mx-thumb`), panel (`.mx-panel`), toast,
entry sheet, pixel player, and footer.

- **Entry sheet** (`dialog.sheet`): what's behind the door, so it's made of the
  same street. A dark timber frame like the calendar's, a pixel snowdrift on
  its roof, a string of fairy lights that chase in steps, a striped shop awning
  with a scalloped edge (one scallop per stripe) as the header, and a day badge
  that is one of the doors: green planks in a gold frame. Title in Silkscreen;
  performer and date in Jersey 15. Then the recording, links, message,
  performer note and Prev/Next. Share and close buttons sit side by side in the
  header's corner. Share opens the phone's share sheet, or copies the day's
  link on a computer; it's hidden on preview entries.
- **Pixel player** (`.mx-player` in a `.media-card`): a square play/pause
  button, a segmented progress bar like a game's health bar with a square
  handle you can drag, and the time in the pixel font. It drives an `<audio>`
  or `<video>` that has no controls of its own. The card is framed like a
  door: ink border, gold inset, with a Silkscreen label ("Listen", "Watch")
  and the equaliser. When the entry has a `cover`, the audio card shows it on
  the left like a record sleeve.
  - **Video** (`.video-card`) adds a dark screen for the picture, a big square
    play button over it while paused, tap-the-picture to play or pause, and a
    full-screen button. Full screen takes the whole card, so the pixel
    controls come along; on iPhone, where only a video can go full screen, it
    falls back to the phone's own player.
- **Covers** (an entry's `cover`): square pixel art in the theme's palette,
  one bold subject on a plain background, no text. Behind a door it fills the
  whole opening (about 36 × 34 px on a phone) and the open panel hides its left
  third, like a picture behind a real door that's ajar. It must still read as
  a blurry blob at that size.
- **Footer** (`.mx-footer`): a row of pixel dots, short reading text, and links
  as `.mx-link`: pixel font, blocky underline. Keep link text short.

The brand's own palette, used by the home page, is midnight blue, cream and
**UT gold**: the gold and black of the ukulele logo. Its buttons are gold with
ink text.

## Theme: one per mixtape

A theme is:

1. **A palette of 11 tokens**, scoped to `[data-theme="<mixtape>"]`:

   | Token | Role |
   | --- | --- |
   | `--mx-bg`, `--mx-bg-2` | page background and the glow at its top |
   | `--mx-text` | text on the background |
   | `--mx-paper` | surfaces you read on (the entry sheet) |
   | `--mx-ink` | text on paper, and every hard shadow |
   | `--mx-accent` | headings, borders, highlights |
   | `--mx-accent-shadow` | the 2px drop under display headings |
   | `--mx-primary`, `--mx-on-primary` | buttons, cards, day badge, audio card |
   | `--mx-secondary`, `--mx-on-secondary` | sheet header, links on paper, small labels |

2. **A signature artwork** in pixel-art style, plus a **square thumbnail**
   cropped from it for the home page card. The thumbnail is set in `theme.css`
   on `.mx-thumb`, not as a token: a relative `url()` inside a custom property
   resolves against the stylesheet that uses it, not the one that defines it.
3. **A signature interaction** lives in the page. Advent has doors you
   open and revisit. Another mixtape could have a jukebox, a cassette rack or
   a pot of gold.
4. **An optional ambient effect**, also in the page: falling pixel snow for
   Advent. It must switch off under reduced motion.

The page sets `<html data-theme="<mixtape>">`. The home page loads every
theme's CSS and sets `data-theme` on each card, so each card previews its
mixtape's look.

### Adding a mixtape

1. Copy `site/advent-2026/theme.css` to `site/<mixtape>/theme.css`, rename the
   selector and set all 11 tokens.
2. Make the artwork and a square thumbnail.
3. Build the page on `../mixtape.css` and `theme.css`, keeping only
   layout-specific CSS in the page. Reuse the entry sheet for submissions.
4. Add the theme to `THEMES` in `site/design/index.html`, and a `<link>` to
   its CSS. Check every component there for contrast: text on primary, on
   secondary and on paper.
5. Add its card to `site/index.html`, with `data-theme` and a `<link>` to the
   theme.
6. Give it a link preview, for when it's pasted in WhatsApp: copy the `og:`
   and `twitter:` tags from the Advent page's `<head>` (absolute URLs), add a
   1200 × 630 card for it to `scripts/share-images.html`, made from its own
   theme and artwork like its page, and its output file to
   `scripts/share-images.mjs`, then run `node scripts/share-images.mjs`
   (needs Playwright). Keep the JPEG under 300 KB, or WhatsApp skips it. The
   home page's preview uses no mixtape's artwork.
7. Write its spec below.

## Themes

### Advent 2026: 8-bit Christmas townhouse

- **Concept.** A snowy pixel-art street at night: a row of timber-framed
  townhouses around a clock tower, with 24 numbered doors. It's the paper
  advent calendar from childhood, made as a video game.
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

- **Artwork.** `assets/calendar.webp` (1086×1448), Jérémie's prototype. Keep
  the sky above the mountains and rooftops transparent, including the space
  inside the crescent moon. Draw the stars in `paintSky()` so the same pattern
  continues from the heading to the skyline. On wide screens, `street-mask.svg`
  follows the buildings so the mountains and woods in `valley.webp` show
  behind them. The valley repeats every four street widths. A whole fir
  stands in front of the left corner. Repeat `snowbank.svg#snow` across
  the screen and keep the cobbled paths under the steps. Phones use the
  full painting. Door positions are measured in `DOORS`. The card thumbnail
  (`assets/thumb.webp`) is door 24, the big double door with wreaths.
- **Heading and footer.** Gold pixel stars frame the Ukulele Tuesday name
  and year above the larger Advent Calendar title. Continue the night sky
  around the lettering, leaving enough clear space to read both lines.
  Carry the cobbles and snow below the street. “Tap a door to open.” and
  the “Privacy” link sit directly on the snow. The link opens the
  privacy information in a new tab.
- **The doors** behave like a paper calendar.
  - Tapping a shut door swings it open on its left hinge (a springy 3D rotate)
    and reveals the entry after 580 ms. With reduced motion, show it immediately.
  - Tapping an open door shows its entry sheet again. Doors don't shut (tried in
    #5, dropped in #26: not everyone wants a to-listen list, and replaying a day
    shouldn't take two taps).
  - An open door stays ajar, showing a thumbnail of what's inside.
  - Unopened rooms have dark blue panes with the toys still visible in silhouette.
    As a door swings open, its windows light up and stay warm on later visits.
    Door 6 lights the Christmas tree. Doors 14 and 18 light the upper and lower
    lanterns on the tower. Door 24 lights the two street lanterns beside it.
  - Earlier unopened doors have a faint, steady gold outline. Future doors are dimmed.
    Today's door has gold sparkles, a raised TODAY badge and a glow around the
    windows even while the glass is dark. All three stay after opening.
    With reduced motion, the windows light instantly and the stars and lights hold steady.
  - Tapping a locked door gives a playful toast instead of an error.
  - On phones a door's tap area is bigger than the painted door: it reaches up
    to 40 artwork px into the wall around it, stopping halfway to the next door
    and short of the snowman (`hitPads`), so a ~35 px door takes a ~60 px tap.
    `?debug` outlines it in dashed yellow.
- **On phones**, give Play a 56 px square, put the time beside the audio label
  and leave the row below for seeking. Close is 46 px square and Prev and
  Next are at least 48 px tall. Closing the entry stops playback.
- **Discoveries.** Count distinct open doors in any order. Replaying a song
  keeps the same count. Use the saved open doors on return visits. Let the
  street change quietly, without badges or announcements. Today's sparkles
  and the chimney smoke are there from the start. Each room still lights up
  with its own door. `MILESTONES` in `advent-2026/index.html` sets how many
  doors each surprise needs.
  - Start with a clear sky. The first door brings a few flakes and winking stars.
    Snowfall builds in steps as more doors open. Fade in the extra flakes
    over one second, keeping their size and speed steady.
  - Every few doors the snowman learns a joke. A little speech bubble
    hints at it when the entry closes. Tapping him tells the newest joke first,
    then cycles through the ones he knows.
  - The fox arrives first, then the hare joins in, and later they play catch.
  - The cat curls up in the window, and later wakes to chase snowflakes.
  - Candles in lit rooms start to flicker now and then. Later the three
    brightest stars start shedding sparks.
  - Keep the tower clock dark and still until the first door opens. When the
    entry closes, light the dial and wind the hands forward to local time.
    The red hand ticks once a second. Skip the wind-up on return visits.
    With reduced motion, show just the local hour and minute without winding.
- **Ambient.** Only one star blinks at a time, then the sky rests for five to
  twelve seconds. Half the blinks go to one of the five gold stars above the
  roofs. Three flare and shed four tiny sparks. Two give a shorter wink. The
  rest go to a faint blue star around the heading. Use the same pixel grid for
  both animations.
  Run the stars at eight frames per second and the chimney smoke at ten.
  The cat beside door 9 tracks a falling snowflake and bats it away.
  Between swipes it blinks, flicks its tail and curls into a ball for a nap.
  Its back rises and falls twice before it sits up again. Keep it on its own
  transparent sprite sheet (`assets/window-cat.png`) over the empty window.
  Pause all three while an entry is open.
  Square flakes drift in front of the rooftops and doors, behind the text.
  A shared breeze carries them left and right. Each flake sways a little
  on its own and keeps its falling speed as the wind changes direction.
  With reduced motion, keep the stars steady, the cat resting and the snowy ground visible.
- **Snowbank.** A fox cub and a hare play catch on either side of the footer.
  Keep the snowball above the lettering as it crosses the path. Their sprite
  sheet uses the same pixel grid as the stars and smoke. Leave the layout and
  tap targets alone. The snowbank starts empty. As soon as each friend is
  earned and the footer is in view, the fox trots in from the left edge of
  the window or the hare bounds in from the right. On return visits they
  can arrive together. Once catch is unlocked, the first throw starts as
  soon as both have arrived. They rest and fidget for 10–25 seconds between
  throws. Pause play while
  an entry is open or the footer is out of view. With reduced motion, show
  only the animals and ball earned so far, at rest. Leave
  the snowbank clear for the organiser's longer preview notice.
- **Voice.** "No peeking!", "Day 20 hasn't been posted yet. Check back soon!" The page shows
  the organiser's announcements and the performers' notes word for word.

## Known gaps

- YouTube embeds still show YouTube's own player: it can't be restyled
  without the YouTube player API.
- The pixel player has no volume control: phones use their buttons, computers
  their system volume.
- The page scripts (entry sheet rendering, pixel player, toast) still live in
  the Advent page. Move them into a shared script when a second mixtape needs them.
