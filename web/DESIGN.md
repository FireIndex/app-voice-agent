# Design

The look of the web app, so that every new page (such as insurance) matches it. The
values live in `style.css` (`:root` at the top), the car pictures in `cars.js`, and the page
parts in `app.js`. When a value changes there, change it here too.

## The idea

- Light and calm: a white page, a lot of space, thin grey borders and soft shadows.
- Big bold headings with one word in an italic serif, in the spirit of ElevenLabs and Sarvam AI.
- Black pill buttons and round white cards.
- One soft light (blue, violet, pink) behind the hero, and one black "luxury" band on the home
  page.
- The navigation sits in a header at the top, never in a sidebar.
- The chat floats on the right. It never takes a column of the page.
- Cars are drawn, never photographed.

## Colours

| Token | Value | Used for |
| --- | --- | --- |
| `--bg` | `#fff` | the page |
| `--soft` | `#f4f4f7` | grey fills: quiet chips, fact tiles, spec pills |
| `--soft-section` | `#f7f7f9` | a grey home section ("How it works") |
| `--line` | `#e7e7ec` | every border and divider |
| `--text` | `#0e1014` | text, black buttons, the user's chat bubbles, the demo banner |
| `--muted` | `#5f6577` | secondary text |
| `--faint` | `#9aa0ae` | hints, placeholders, small icons |
| `--accent` | `#5b5cf6` | counts, the mic button, "Soon" badges, focus rings |
| `--accent-soft` | `#eef0ff` | the background behind accent icons and counts |
| `--red` | `#e5484d` | the saved heart, errors, the end-voice button |
| `--gold` | `#f7dc9b` → `#e6b15a` → `#f7dc9b` | the italic word on the black band |

Other colours, used only in these places:

| Where | Colours |
| --- | --- |
| The hero light | `rgb(99 132 255 / 55%)`, `rgb(150 100 255 / 45%)`, `rgb(255 120 190 / 35%)`, blurred 28px |
| The hero's italic words | a gradient `#4c6fff` → `#9a6bff` → `#ff6fae` |
| The black band | a radial gradient `#22203f` → `#0b0c10`; text white, muted text `#a3a7b6` |
| The orb | a turning ring of `#6d8bff`, `#a77bff`, `#ff8fc8`, `#7fd3ff` |
| The "ready" dot | `#22c55e` |
| The feature tick | `#16a34a` |
| The demo banner | `--text` background, `#c9ccd6` text, the first words in white |
| A challan's status pill | pending: `#fdecec` fill, `#c62d32` text; paid: `#e6f6ec` fill, `#1d7a45` text |

## Type

| Font | Used for |
| --- | --- |
| Inter | all text, buttons and chips |
| Plus Jakarta Sans | headings, prices, big numbers, the brand name |
| Instrument Serif, italic | one word in a big heading (`<em>`), the step numbers, the carmaker strip |
| Noto Sans Devanagari | Hindi words: it is in every font list, so Hindi letters fall back to it |

All four come from Google Fonts (`index.html`).

| Element | Font | Size | Weight | Letter spacing | Line height |
| --- | --- | --- | --- | --- | --- |
| Hero heading | Plus Jakarta Sans | `clamp(54px, 6.6vw, 98px)` | 800 | -0.055em | 0.96 |
| Section heading | Plus Jakarta Sans | `clamp(38px, 4.6vw, 62px)` | 800 | -0.045em | 1.02 |
| Page heading (results, compare) | Plus Jakarta Sans | 36px | 800 | -0.035em | normal |
| Listing name | Plus Jakarta Sans | 34px | 800 | -0.03em | normal |
| Big numbers (home strip) | Plus Jakarta Sans | 44px | 800 | -0.04em | 1.1 |
| Price | Plus Jakarta Sans | 22px on a card, 34px on the listing | 800 | -0.02em | normal |
| Card name | Plus Jakarta Sans | 16px | 700 | -0.02em | normal |
| Body text | Inter | 15px | 400 | 0 | 1.5 |
| Lead text | Inter | 18px in the hero, 17px in sections | 400 | 0 | 1.5 |
| Chips | Inter | 13px | 400 (500 for quiet chips) | 0 | 1.5 |
| Eyebrow over a page heading | Inter | 13px | 500 | 0 | 1.5 |
| Kicker over a heading | Inter, capitals | 12px | 600 | 0.14em | 1.5 |
| Specs on a card | Inter | 12px | 500 | 0 | 1.5 |

**The italic word:** `<h2>Talk the way <em>you talk</em></h2>`. It is Instrument Serif, weight
400, italic. In the hero it takes the light's gradient; on the black band it is gold. Use one
italic word or short phrase per heading, never a whole sentence.

## Space and layout

- **The middle column** (`.container`): at most 1280px wide, with 32px at the sides (16px on a
  phone). Every page but home sits in it by itself (`render` in `app.js`).
- **With the chat open** on a screen 1200px or wider, the column gets `padding-right: 372px +
  40px`, so nothing hides under the chat. Full-width backgrounds still run under it.
- **Header:** 68px high, stays on top, white at 78% with a blur. The demo banner sits above it.
- **Home sections:** 104px above and below (64px on a phone). A section's heading block is at
  most 680px wide, with 44px down to its content.
- **Other pages:** 36px below the header and 120px at the bottom (room for the chat button).
- **Grids:** cards `repeat(auto-fill, minmax(220px, 1fr))`, body type tiles
  `repeat(auto-fit, minmax(170px, 1fr))`, both with a 16px gap. "How it works" is two columns
  with a 64px gap.

## Corners, borders and shadows

| Token or value | Size | Used for |
| --- | --- | --- |
| `--round-xl` | 28px | the chat, the listing boxes, the compare table, the empty box, dialogs |
| `--round` | 20px | car cards and large car pictures |
| `--round-sm` | 12px | small boxes |
| 24px | | body type tiles |
| 32px | | the service cards on home |
| 999px | | buttons, chips, header links, badges (pills) |

- **Borders:** 1px solid `--line`. A dashed `#d6d7de` border means "empty" or "coming soon".
- **Shadows:** `--shadow` for a card on hover; `--shadow-lift` for floating cards, a tile on
  hover and the sample chat; `--shadow-float` for the chat, its button and dialogs. No other
  shadows.

## The parts

### Demo banner

On every page, at the very top: a black strip, 13px, "Demo project." in white bold. Never remove
it (plan: safety rules).

### Header

The brand on the left (the orb and "Kaunsi Gaadi?", Plus Jakarta Sans 800, 18px). The links in
the middle: pills, the active one with a light grey fill, with a count next to "Cars". On the
right, the shortlist button (pictures of the 3 newest saved cars, a red heart and the count:
FR-12) and the black "Talk" button. "Challan check" is a link like the others. A service that is
not ready (insurance) shows its name in grey with a "Soon" badge.

### Buttons

| Class | Look | Height | Where |
| --- | --- | --- | --- |
| `.button` | white, grey border | 44px | everywhere |
| `.button.primary` | black, white text | 44px | the one main action of a part |
| `.button.small` | | 40px | the header |
| `.button.big` | | 54px | the hero |
| `.button.light` | white | 44px | on the black band |

All buttons are pills with 600-weight text. On hover they rise 1px and get `--shadow`. A
disabled button is at 40% opacity.

### Chips

- `.chip`: a white pill with a grey border. A click sends its words to the chat, as if typed
  (`data-action="ask"`).
- `.chip.quiet`: a grey pill with no border, not clickable. It only shows a value: search
  limits on the results page, feature names in a comparison.

### Car card

From the top: the car picture, with its number ("#1") on the top left and a heart on the top
right; the model name; "variant · Listing ID"; the price; a thin line; six specs in two columns,
each with an icon (year, km, owner, seller, fuel, gearbox); the city with a pin. The picture and
the name open the listing. The heart fills red when the car is saved. "Pehli wali" means card
#1, so the results always show the numbers.

### Car pictures (`cars.js`)

- A side view in a 400 x 200 SVG, on a soft backdrop (`.car-art`: white fading into the paint's
  backdrop colour).
- Six shapes: hatchback, sedan, SUV, MUV, van and coupe. `SHAPE_OF` maps every body type in the
  data to one of them (luxury and hybrids to sedan, pickups to SUV, wagons to MUV,
  convertibles to coupe).
- The paint comes from the model, so a model always looks the same. 8 bright paints (blue,
  yellow, green, coral, violet, teal, orange, pink). The luxury makers (Mercedes-Benz, BMW,
  Audi, Jaguar, Porsche, Bentley, Volvo, Mini) get 5 classic paints (obsidian, silver, pearl,
  navy, wine).
- Each car has a body that is lighter at the top and darker at the bottom, a light shoulder
  line, tinted glass, 5-spoke wheels and a soft shadow on the ground.
- Sizes: the default on cards, `.large` on the listing page, `.tiny` in the header. For a
  picture that is not a listing, pick the paint by name: `carArt({ body_type: "SUV", model: "" },
  "", "blue")`.
- Never a photo, never the dataset's images (plan). The listing page says the picture is a
  drawing.

### Hero (home)

Full width, at least the first screen high (the window minus the banner and the header). White,
with the soft light at the bottom and a fine white grid (64px squares) that shows more towards
the bottom. In the middle: the "Voice assistant" label with a green dot, the heading, two lines
of lead text, "Talk" and "Browse" buttons, example chips, and three drawn cars (a yellow
hatchback, a blue SUV and a green sedan) with two floating chat lines. The floating lines are
hidden on screens below 1100px.

### Home sections, in order

1. **Strip:** four big numbers, then the carmakers' names moving left in grey italic serif.
2. **"Pick a shape":** a tile per body type: a big car, the name, one line and a count pill. On
   hover the tile rises and its car drives 8px.
3. **"Talk the way you talk"** (grey band): three steps with serif numbers 01 to 03, and a sample
   chat card with "Try this chat".
4. **"The luxury shelf"** (black band): the gold italic word, white car cards and a light
   "See all" button.
5. **Services:** a card for each service besides car search, two side by side and stacked on a
   phone (`.service-card`): the icon in a soft violet box, then the kicker, the heading (28 to
   36px) and one line. 40px padding (28px on a phone). The challan check is live: a solid
   border, "Now live", and two buttons ("Check challans", "Try UP14X8705"). Insurance is coming
   soon (`.upcoming`): a dashed border and a "Soon" badge after the kicker.
6. **Footer:** the brand, the tagline and the demo note.

### Page heading (results, compare, shortlist)

A small grey eyebrow line, then the 36px heading. Tools for the page sit on the right, such as
the sort menu (`.sort`: a white pill with a sort icon and a plain select).

### Listing page

A back link. Two boxes side by side: the picture, and the details (name, variant, big price, six
grey fact tiles, buttons). Below them, "Specifications" (label on the left, value on the right,
thin lines between) and "Features" (grey pills with a green tick). A value that is missing says
"Not in our data".

### Compare

A table inside a rounded box, with a fixed layout: the labels take 150px and the cars share the
rest. Each car's picture and name head its column.

### Challan page

The page heading ("Traffic challans"), then the number box: a white pill like the chat's text
box, with a black "Check" button inside. Under it, an error line in red (only when the API
refused the number) and the demo note. After a check: a white box saying whose challans they
are (a licence number only by its last 4 characters) and the count with the amount still to
pay, in italic serif. Then one white card per challan, newest first: the offence (18px, bold),
the date and place, the challan number; on the right the fine (22px, 800) and a status pill.
On a phone the fine and the pill go under the text.

### Empty page

A dashed box with a violet drawn hatchback, a short title, one line of text, and chips to say.

### Chat

- **Folded:** a black pill, "Ask Kaunsi Gaadi" with the orb, 20px from the bottom right. The chat
  starts folded, so the home page runs edge to edge.
- **Open:** a glass panel 372px wide, 16px from the right and the bottom, up to 760px high:
  white at 86% with a 24px blur, 28px corners and `--shadow-float`.
- **Head:** the orb, the name and a status line; the red end-voice button (only while voice is
  on); the fold button.
- **Messages:** the user's in black bubbles on the right, the bot's in white bubbles on the
  left. The bubble corner next to the speaker is 6px. Three moving dots while the agent works,
  and the seconds under a typed reply.
- **Bottom:** chips with what to say on this page, then the text box: a pill with the mic
  (accent), the input and a black send button.
- **Phone:** a sheet at the bottom, 78% of the screen high.

### The orb and its states

| State | The orb | Status line |
| --- | --- | --- |
| idle | turns slowly (6 s) | "Type or talk · Hindi, English, Hinglish" |
| connecting, thinking | turns fast (1 s) | "Connecting the voice…", "Thinking…" |
| listening | rings go out (1.6 s) | "Listening…" |
| speaking | breathes (0.8 s) | "Speaking…" |
| muted | turns slowly | "Mic is off" |

The voice states come from the voice agent's `lk.agent.state` (see `README.md`).

### Consent dialog

White, 28px corners, 32px padding, over a dark blurred backdrop. The orb on top, then the text,
then "Not now" (white) and "I agree" (black).

## Icons

Line icons in a 24 x 24 box: stroke 1.8, round ends, the text colour, no fill (a saved heart is
filled). They are in `ICONS` in `app.js`; `icon("heart")` draws one, and `data-icon="heart"` adds
one to an element in `index.html`. 18px by default, 15px next to small text, 32px in the
service cards on home.

## Motion

- **Clicks and hovers:** 0.15s for buttons and chips, 0.2 to 0.25s for cards, tiles and the chat
  opening, 0.4s for the car on a tile.
- **Loops:** the orb 6s, the floating chat lines 5s, the carmaker strip 60s, the green dot 2s,
  the typing dots 1.2s.
- Keep motion slow and small: a rise of 1 to 4px, a move of 8px at most.
- When the computer asks for less motion, every animation stops (the end of `style.css`).

## Smaller screens

| Width | What changes |
| --- | --- |
| 1200px and wider | the open chat sits beside the middle column |
| 1100px and less | no floating chat lines; "How it works" in one column; the numbers two in a row; the listing boxes one under the other |
| 860px and less | the header links move to a second row that scrolls; "Talk" leaves the header (the chat button stays); 16px at the sides; sections 64px; the chat becomes a sheet at the bottom |

## Words on the page

- The interface is in plain English. Things to say (chips, examples) are in Roman Hinglish, the
  way people type them. The bot answers in Devanagari with English car words.
- Prices: ₹60,000 below a lakh, then ₹2.2 lakh, then ₹1.95 crore. Km with Indian grouping:
  1,13,598 km. Owners: 1st owner, 2nd owner.
- A missing value says "Not in our data", never a guess.
- Never say a car is for sale or booked. The banner and the footer say the listings are 2023
  samples.

## Rules

Do:

- Take colours, corners and shadows from `:root`. A new colour gets a token there first.
- Give each big heading one italic serif word.
- Use one black button per part for the main action, white for the others.
- Show the card numbers (#1, #2) wherever "pehli wali" can point to a car.

Don't:

- Add a sidebar: the navigation stays in the header.
- Use photos, the dataset's images or carmaker logos.
- Add strong colours to a part: the colour comes from the car pictures and the hero light.
- Use heavy shadows, thick borders or square corners.

## Adding a page or a service (such as insurance)

1. Add the page's name to `Page` in `agent/screen.py` and to `PAGES` in `app.js`.
2. In `index.html`, turn its "Soon" line in the header into a link:
   `<button data-action="page" data-page="challans">`, as the challan check did.
3. Build it from the parts above: a page heading, white boxes with 28px corners, chips. It sits
   in the middle column by itself.
4. Add its chips in `suggestions()` in `app.js`.
5. Look at it in Chrome at 1440, 1024 and 390px wide, with the chat open and folded.
