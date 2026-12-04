# Cayman Quest — game board (prototype v0.4)

![Cayman Quest board](preview/cayman-quest-board_preview.jpg)

A print-ready board for **Cayman Quest**, built from the "Revised Rules" document and the designer's
feedback. Every location from the rules sits beside a road made of squares, on a real map of Grand
Cayman, with six colour garages, a storm tracker around the top and right edges, card spaces for the
three Points piles and the Wha' Happ'nin' deck, and the designer's title logo.

## Files

| File | Use it for |
|---|---|
| `print/cayman-quest-board_PRINT-27x18in.pdf` | Any professional printer. Fonts embedded, 27″ × 18″ trim plus 1/8″ bleed (27.25″ × 18.25″ page, TrimBox set). |
| `print/cayman-quest-board_TGC-six-fold_8175x5475.png` | Upload to The Game Crafter's **Six-Fold Game Board** (27″ × 18″). 8175 × 5475 px at 300 DPI = their template size, bleed included. |
| `print/cayman-quest-board_print-at-home_Letter.pdf` | Quick playtest copy: 9 US Letter pages (landscape) at 100% plus an assembly page. Tape together and glue to foam board. |
| `print/cayman-quest-board_PROOF-with-fold-and-trim-lines.pdf` | Same board with trim (magenta), safe area (blue) and fold lines (red dashed) drawn on. Not for printing. |
| `source/cayman-quest-board_editable.svg` | Edit in Inkscape, Illustrator or Affinity. Install the free fonts Barlow, Barlow Semi Condensed and Lilita One first. |
| `source/generator/` | The script that draws the board. `build.sh` rebuilds every file above. |

## Print specs

- **Size:** 27″ × 18″, six-fold (folds to 9″ × 9″). Folds at 9″ and 18″ across, 9″ down.
- **Bleed:** 0.125″ on every side, nothing important within 0.3″ of the edge.
- **Road squares:** 0.60″ wide and about 0.80″ long, so a car token up to about 3/4″ (19 mm) fits.
- **Places:** 0.66″ squares beside the road; garages are 0.72″ house shapes.
- **Card spaces:** Points piles 2.75″ × 3.75″ (portrait); Wha' Happ'nin' 3.75″ × 2.75″ (landscape, like the card design). Sized for standard poker cards (2.5″ × 3.5″).
- **Title logo:** printed at about 196 pixels per inch. A larger original (2400 px wide or more) would print sharper.
- **Colour:** RGB. The Game Crafter wants RGB PNG. A factory that asks for CMYK can convert the PDF.

## What's on the board

- **Roads made of squares,** like The Game of Life: 86 squares on the roads and boat lane, 10 of them roundabouts where roads meet.
- **49 places beside the road:** 43 locations (8 beaches, 10 tourist spots, 11 bars, 14 community buildings) and 6 garages. Each place joins one road square (its turn-in, tinted in the place's colour) by a short driveway. Moving from the road into a place, or back out, counts as 1 square. Places at the end of a dead-end road sit at the end of it.
- **Storm tracker:** starts at the bottom-right "Storm Tracker" box, climbs the right edge (rounds 1–10, Life in Paradise) and runs left along the top (rounds 11–20) to the card spaces. Coloured bars beside the rounds name each phase and summarise its rule.
- **Card spaces** (top-left): Wha' Happ'nin', Good Times, Caymankind and Preparation, in the colours of the designer's card art.
- **Map key** with the symbols only, kept small.
- **Boat link:** Barkers – Stingray City – Rum Point, running in rounds 1–15.
- The longest trip between two places by road is 47 squares; Barkers to Gun Bay is 41.

## Choices to confirm

1. **Turning in costs moves.** In the simulation the average score dropped from about 31 to about 24, because every visit now costs a square in and a square out. That's the slower, more deliberate game the designer asked for; the turning-in rule could be softened if it feels too slow.
2. **Garage colours:** Red, Blue, Yellow, Orange, White, Black. The car tokens need to match.
3. **Garage spots** (picked for fairness, see below): Seven Mile Beach, South Sound, Savannah, Breakers, North Side by Old Man Bay, East End by Colliers.
4. **Places I could not confirm:** Kelly's (put in West Bay) and Pirates Cove (put in Breakers). The Humane Society is in West Bay, Foster's has an East End store and Eagle Rays is in East End because the designer asked for them there.
5. **Card size:** spaces assume standard poker-size cards.

## Balance check

A simple bot played 1,000 games from each garage on the v0.4 board (20 rounds, no cards or missions,
boats stopping at round 16), assuming each Caymankind drop-off accepts a delivery from a player once per game:

| Garage | Where | Avg score | Squares to nearest Food / Home / Sandbags |
|---|---|---|---|
| Red | Seven Mile Beach | 25.3 | 6 / 3 / 4 |
| Orange | East End | 24.7 | 7 / 26 / 6 |
| Black | Breakers | 23.8 | 8 / 15 / 4 |
| White | North Side | 23.6 | 10 / 23 / 11 |
| Yellow | Savannah | 23.2 | 11 / 10 / 5 |
| Blue | South Sound | 23.0 | 9 / 10 / 8 |

The gap between the best and worst garage is 2.3 points. The bot is simple, so compare garages against each other rather than trusting the exact scores.

## Earlier studies (simulated on v0.2)

**Boat link (v0.2).** Suggested in feedback: link Barkers and Rum Point via Stingray City without losing the
risk of a trip to West Bay. With boats running all game, east-side players reached West Bay more often
(22% of games against 14%) but fewer games ended with someone stranded far from home (1.7% against 2.7%).
Stopping the boats at round 16 kept most of the access (20%) with the same stranding risk as no link (2.8%).
Daytime-only boats stranded more players (4.7%) and gave less access, so that rule was left out.

**Board size (v0.2).** Asked whether the board should be bigger, since players can move up to 12 squares a turn.
The 12 is two moves of up to 6 with one stop each; players used their whole roll in fewer than half of moves.
Adding 25% more road dropped scores by about 3 points and more than doubled the gap between garages, and
27″ × 18″ is already The Game Crafter's largest board. Recommendation: keep the size. Turning in (v0.3)
now makes each visit cost more moves, which slows the game in a similar way.

## Rules questions the board raised

- **Unlimited drop-offs.** As written, a player can deliver to the same drop-off again and again. The bot found that shuttling supplies beats touring the island, especially at a Hurricane Shelter, which is both a pick-up and a drop-off. A limit like the Good Times rule (once per drop-off per player) fixes it.
- **Home Supplies are all in George Town** (Kirk Home, A.L. Thompson's, Cost-U-Less). The East End and North Side garages are 20+ squares from the nearest one.
- **Beach BBQ cards 54 and 55** differ: one allows food from your car or garage, the other only from your car.
- **Tropical Storm Watch** ("+1 for missions earning Preparation Points") could say which missions count.

## Changes

- **v0.4:** Eagle Rays moved to East End (Queen's Highway, by Gun Bay); Old Man Bay and Spotts moved to the coast side of their roads; the Turning In and Supply Runs notes removed so the map key is smaller.
- **v0.3:** roads drawn as squares; every place moved beside the road with a turn-in square; storm tracker moved to the top and right edges as the designer sketched it, with phase summaries in the coloured bars; card spaces for the three Points piles and Wha' Happ'nin' in the designer's colours (supply-card spaces removed); On Your Turn, When the Storm Arrives and Storm Phases panels removed; designer's title logo; district names removed to cut clutter.
- **v0.2:** boat link Barkers – Stingray City – Rum Point (rounds 1–15); Barkers moved to West Bay's north-east tip as the dock.
- **v0.1:** first board.

## Credits

- Title logo and card colours: the game's designer.
- Coastline: © OpenStreetMap contributors, ODbL 1.0 (via the `@geo-maps/countries-land-100m` package). Keep the small credit printed on the board.
- Icons: Lucide (ISC licence). Fonts: Barlow, Barlow Semi Condensed and Lilita One (SIL Open Font License).
