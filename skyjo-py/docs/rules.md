# Skyjo rules

Source tags used below:

- **[P]** Magilano's English rule sheet (the publisher's own PDF, hosted by Philibert): https://www.philibertnet.com/fr/product/attachment/5943
- **[R]** RulesPal, a web copy of the same text: https://rulespal.com/skyjo/rulebook
- **[O]** Official Game Rules, a third-party summary despite its name: https://officialgamerules.org/game-rules/skyjo/

All three were read in full. When they differ, [P] is the authority.

## Deck

150 cards. [P, R, O]

| Value | Copies | Colour on the real cards [P] |
|---|---|---|
| -2 | 5 | dark blue |
| -1 | 10 | dark blue |
| 0 | 15 | light blue |
| 1 to 4 | 10 each | green |
| 5 to 8 | 10 each | yellow |
| 9 to 12 | 10 each | red |

Counts: [P, R]. [O] gives only the total and the range -2 to 12.

Players: 2 to 8. [R, O] ([P] does not say.)

## Setting up a round

1. Shuffle all cards. Deal 12 face down to each player. [P, R, O]
2. Turn one card face up to start the discard pile. The rest is the face-down draw pile. [P, R, O]
3. Each player lays the 12 cards in a grid of 4 columns by 3 rows. [P, R, O]
4. Each player turns two of their own cards face up, their choice. [P, R, O]

## Who starts

- Round 1: the highest sum of the two face-up cards. A 12 and a -2 (10) beats a 4 and a 2 (6). [P, R, O]
- Later rounds: the player who ended the previous round. [P, R, O]
- Play goes clockwise. [P, R, O]

## A turn

Do exactly one of these.

**A. Take the top discard.** [P, R, O]
You must swap it with one of your 12 positions, face up or face down. You may not look at a face-down card before choosing it. The new card goes in face up; the old card goes face up on the discard pile. You cannot put the taken card straight back.

**B. Draw the top card of the draw pile and look at it.** [P, R, O] Then either:
- **Keep it:** swap it in as in A. [P, R, O]
- **Throw it away:** put it on the discard pile, then turn one of your face-down cards face up. The reveal is compulsory. [P, R, O]

## Clearing a column

- Three equal face-up cards in one column: the whole column goes to the discard pile and no longer counts. [P, R, O]
- It is compulsory, including for -2, -1 and 0. [P, R: "has to place"; O: "immediately remove"]
- It applies after a swap and after a flip ("uncovered or places"). [P, R]
- It applies during the last turns and at the final reveal of hidden cards. [P, R]
- Order: the card you swapped out goes on the discard pile first, the three matching cards on top of it. [P, R] So the next player can take one of the cleared values.
- Columns only, never rows. ([P] calls a column a "vertical row".) [P, R, O]

## Ending a round

- The round ends as soon as a player has all their cards face up. [P, R, O]
- Every other player then gets one more turn. The player who ended it gets no further turn. [P, R, O]
- Then all remaining face-down cards are turned up, matching columns are cleared [P, R], and each player adds up what is left.

## Scoring and doubling

- The round score is the sum of the remaining cards and is added to the running total. It can be negative. [P, R, O]
- The player who ended the round must have the lowest round score. If someone else has the same or less, the ender's round score is doubled. [P, R]
- Only positive scores double. Zero and negative scores stay as they are. [P, R, O]

## End of the game

- The game ends at the end of a round in which someone has reached a total of 100 or more. [P, R, O]
- The lowest total wins. [P, R, O]

## Where the sources disagree or are silent

| Topic | What the sources say | Suggestion for the app |
|---|---|---|
| Ender ties for lowest | [P, R]: doubled. [O]: only says "does not have the lowest score", which could be read as a tie being safe. | Double on a tie (publisher, and the user's decision). |
| Tie for highest starting pair | [O], in a note: the younger player starts. [P, R]: silent. | Suggestion: the first tied player in seat order. |
| First discard is an 8 | [O] only: shuffle it back and turn another. | Suggestion: ignore. It is not in the publisher's sheet. |
| Columns cleared at the final reveal | [P, R]: yes. [O]: not stated (its column rule is general). | Yes. |
| Discard order after a clear | [P, R]: swapped card first, triplet on top. [O]: silent. | Follow [P]. |
| Clear caused by a flip | [P, R]: "uncovered or places". [O]: "face-up", does not name flips. | Clear immediately (user's decision). After a throw-away-and-flip the triplet lands on top of the thrown card. |
| Draw pile runs out | All three silent. | Reshuffle the discard pile, keeping its top card face up (user's decision). |
| Tied lowest total at game end | All three silent. | Suggestion: shared win. |
| Player clears every column | All three silent. | Suggestion: no face-down cards left, so this ends the round as usual; score 0. |
| Player count | [R, O]: 2 to 8. [P]: silent. | 2 to 8. |

## The user's decisions against the sources

| Decision | Matches? |
|---|---|
| 2 to 8 players | Yes [R, O]. [P] silent. |
| Each player picks two cards to flip | Yes [P, R, O]. |
| Highest starting pair goes first; afterwards whoever ended the last round | Yes [P, R, O]. Pair ties are only covered by [O] (youngest). |
| Three matching face-up cards in a column go at once, including after a flip | Yes [P, R]. [O] agrees it is immediate but does not mention flips. |
| Ender tied or beaten: round score doubles, only if positive | Yes [P, R]. [O] matches on "beaten" and "positive only"; unclear on ties. |
| Game ends at 100; lowest total wins | Yes [P, R, O]. |
| Empty draw pile: reshuffle discards, keep the top card | Sources silent. House rule. |

No source contradicts any of the decisions.

## Implementation notes (suggestions)

- Draw pile empty: reshuffle at the moment a draw is needed, or as soon as it empties. Either is fine; the discard top never moves.
- Clear columns right after each swap or flip, then test "all face up" to see whether the round ended.
- At the final reveal, clear columns first, then compare scores, then double, then add to totals.
