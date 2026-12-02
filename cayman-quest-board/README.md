# Cayman Quest — game board (prototype v0.2)

![Cayman Quest board](preview/cayman-quest-board_preview.jpg)

A print-ready board for **Cayman Quest**, built from the "Revised Rules" document. Every
location in the rules is on the map, on a road made of countable squares, with six colour
garages, a 20-round storm tracker, card spaces and quick-reference panels.

## Files

| File | Use it for |
|---|---|
| `print/cayman-quest-board_PRINT-27x18in.pdf` | Any professional printer. Vector, fonts embedded, 27″ × 18″ trim plus 1/8″ bleed (27.25″ × 18.25″ page, TrimBox set). |
| `print/cayman-quest-board_TGC-six-fold_8175x5475.png` | Upload to The Game Crafter's **Six-Fold Game Board** (27″ × 18″). 8175 × 5475 px at 300 DPI = their template size, bleed included. |
| `print/cayman-quest-board_print-at-home_Letter.pdf` | Quick playtest copy: 9 US Letter pages (landscape) at 100% plus an assembly page. Tape together and glue to foam board. |
| `print/cayman-quest-board_PROOF-with-fold-and-trim-lines.pdf` | Same board with trim (magenta), safe area (blue) and fold lines (red dashed) drawn on. Not for printing. |
| `source/cayman-quest-board_editable.svg` | Edit in Inkscape, Illustrator or Affinity. Install the free fonts Barlow, Barlow Semi Condensed and Lilita One first. |
| `source/generator/` | The script that draws the board. `build.sh` rebuilds every file above. |

## Print specs

- **Size:** 27″ × 18″, six-fold (folds to 9″ × 9″). Folds at 9″ and 18″ across, 9″ down. Text is kept off the folds.
- **Bleed:** 0.125″ on every side. Keep anything important 0.25″ inside the edge (it is).
- **Squares:** location squares 0.68″ (17 mm), plain road squares 0.58″, centres about 0.86″ apart. A car token up to about 3/4″ (19 mm) long fits.
- **Card spaces:** 2.72″ × 3.78″, for standard poker-size cards (2.5″ × 3.5″).
- **Colour:** RGB. The Game Crafter wants RGB PNG. A factory that asks for CMYK can convert the PDF.

## What's on the board

- **84 squares:** 43 locations (8 beaches, 10 tourist spots, 11 bars, 14 community buildings), 6 garages, 29 plain road squares and 6 boat squares linking Barkers, Stingray City and Rum Point.
- **Map:** the real Grand Cayman coastline, stretched so George Town and Seven Mile Beach have room. Roads follow the real main roads: West Bay loop, Seven Mile corridor, a small George Town grid, South Sound, the south coast road, Frank Sound Road, Queen's Highway and the North Side road out to Rum Point.
- **Storm tracker:** a hurricane spiral with Start, rounds 1–20 coloured by phase, and Storm Arrives in the eye.
- **Panels:** On Your Turn, When the Storm Arrives (distance scoring), Storm Phases, Map Key with supply rules.
- **Card spaces:** Wha' Happ'nin' deck, Food, Home Supplies and Sandbags piles.
- The longest trip between any two squares is 31 while the boats run and 44 by road. Barkers to Gun Bay is 23 with the boat, 38 by road.

## Choices to confirm

1. **Board size:** six-fold 27″ × 18″ (The Game Crafter's standard). The island is long and thin, so a square 18″ × 18″ board would make the squares too small.
2. **Garage colours:** Red, Blue, Yellow, Orange, White, Black. The car tokens need to match.
3. **Garage spots** (picked for fairness, see below): Seven Mile Beach, South Sound, Savannah, Breakers, North Side by Old Man Bay, East End by Colliers.
4. **Boat link:** boats run Barkers – Stingray City – Rum Point in rounds 1–15 and stop at the Tropical Storm Warning (round 16). Cars at sea then go back to the nearest dock. Barkers sits at West Bay's north-east tip (still Barkers National Park) so it can be the dock.
5. **Places I could not confirm:** Kelly's (put in West Bay) and Pirates Cove (put in Breakers). The Humane Society is in West Bay and Foster's has an East End store because the rules say so.
6. Labels use the rules' names with apostrophes added (Foster's, Fidel Murphy's, Salty's, A.L. Thompson's).

## Balance check

A simple bot played 1,500 games from each garage on the v0.2 board (20 rounds, no cards or
missions), assuming each Caymankind drop-off accepts a delivery from a player once per game. Average score:

| Garage | Where | Avg score | Squares to nearest Food / Home / Sandbags |
|---|---|---|---|
| Red | Seven Mile Beach | 32.0 | 4 / 1 / 2 |
| Blue | South Sound | 31.6 | 6 / 7 / 5 |
| Yellow | Savannah | 31.4 | 8 / 7 / 3 |
| Orange | East End | 30.8 | 6 / 23 / 5 |
| Black | Breakers | 30.7 | 7 / 12 / 2 |
| White | North Side | 30.0 | 9 / 20 / 10 |

The gap between the best and worst garage is 2.0 points. My first placement had a 4-point gap, so two garages were moved.

## v0.2: the boat link

Suggested in feedback: link Barkers and Rum Point via Stingray City so West Bay is easier to reach,
without losing the risk of a trip to West Bay. Barkers to Rum Point is now 8 squares by boat
against 43 by road, and the longest trip drops from 44 to 31 squares while the boats run.

| Option | East-side players who reach West Bay | Games ending 11+ squares from home | Gap between garages | Avg score |
|---|---|---|---|---|
| No boat link | 14% | 2.7% | 2.4 | 31.0 |
| Boats run all game | 22% | 1.7% | 1.9 | 31.2 |
| Boats run in daytime only | 18% | 4.7% | 2.4 | 30.9 |
| Boats stop at round 16 (on the board) | 20% | 2.8% | 2.0 | 31.1 |
| Daytime only and stop at round 16 | 17% | 2.7% | 2.2 | 31.0 |

Boats running all game let more east-side players reach West Bay, but fewer games end with someone
stranded far from home. Stopping the boats at round 16, when Stingray City closes anyway, keeps most of the
access and puts the end-of-game risk back where it was. That is the rule printed on the board.
The bot rarely makes the long trip, so compare the options rather than read the exact percentages.

## Board size: should it be bigger?

Asked in feedback, since players can move up to 12 squares a turn. Recommendation: keep the size.

- The 12 is two separate moves (day and night) of up to 6, with one stop each; the average roll per move is 3.5.
- 43 of the 84 squares are places, so the next one is usually 1–3 squares away. In the simulation players moved about
  2 squares per move and used their whole roll in fewer than half of moves: the one-stop rule limits them more than the dice.
- West Bay to East End is 38 squares by road, about 5–6 turns of a 20-round game.

Same bot, 800 games per garage for each size, boats stopping at round 16:

| Board | Squares | West Bay to East End | Avg score | Good Times places visited | Games ending 11+ squares from home | Gap between garages |
|---|---|---|---|---|---|---|
| Current | 84 | 38 | 31.1 | 10.4 | 3% | 1.8 |
| 25% more road | 102 | 45 | 28.3 | 10.2 | 5% | 4.8 |
| 50% more road | 122 | 54 | 25.2 | 9.3 | 14% | 4.9 |
| Double | 172 | 76 | 19.9 | 7.5 | 12% | 3.8 |

A bigger board lowers scores, strands more players, and makes the far garages unfair again. 27″ × 18″ is also The Game
Crafter's largest board. If the island feels small in playtesting, change a rule instead (land exactly on the roll to stop at a
place) or add a few squares only on the long country roads, then re-check garage fairness.

## Rules questions the board raised

- **Unlimited drop-offs.** As written, a player can deliver to the same drop-off again and again. The bot found that shuttling supplies beats touring the island: Foster's West Bay is 1 square from the Humane Society, and a Hurricane Shelter is both a pick-up and a drop-off. A limit like the Good Times rule (once per drop-off per player) fixes it.
- **Home Supplies are all in George Town** (Kirk Home, A.L. Thompson's, Cost-U-Less). The East End and North Side garages are 20+ squares from the nearest one. A Home Supplies stop in the east would even things out.
- **Beach BBQ cards 54 and 55** differ: one allows food from your car or garage, the other only from your car.
- **Tropical Storm Watch** ("+1 for missions earning Preparation Points") could say which missions count: the three Be Prepared missions, side missions, or every Preparation award.

## Changes

- **v0.2:** boat link Barkers – Stingray City – Rum Point (rounds 1–15); Barkers moved to West Bay's north-east tip as the dock; Storm Warning now also closes the boats.
- **v0.1:** first board.

## Credits

- Coastline: © OpenStreetMap contributors, ODbL 1.0 (via the `@geo-maps/countries-land-100m` package). Keep the small credit printed on the board.
- Icons: Lucide (ISC licence). Fonts: Barlow, Barlow Semi Condensed and Lilita One (SIL Open Font License).
