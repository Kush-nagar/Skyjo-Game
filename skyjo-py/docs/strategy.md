# Strategy for the computer players

## Sources and how much to trust them

- [PRE] F. Reichel, "A Mathematical Analysis and Simulation-Based Evaluation of Local Decision Rules in Skyjo", preprint, not peer reviewed: https://www.preprints.org/manuscript/202601.0112 . Two players, threshold policies only; does not study which card to flip or when to end.
- [BYP] BoostYourPlay, hobby tips: https://boostyourplay.com/win-at-skyjo-12-tips-and-strategies-to-win-more-often/
- [PS] Playschnitzel rules page with a few tips: https://www.playschnitzel.com/skyjo-rules
- Not usable: a Reddit thread could not be fetched; a BoardGameGeek thread returned only the question.

**[own]** marks reasoning or a number not taken from a source. All [own] numbers are starting points to tune by simulation.

## Public information only

A computer player may use: all face-up cards, its own drawn card, cards it has seen go to the discard pile, and how many face-down cards each player has. Never hidden values or draw order.

```
unseen = full deck counts
         - every face-up card on every board
         - every card in the discard pile (including cleared columns)
         - my drawn card
mu     = average of unseen        (about 5.07 at the start)
```

After a reshuffle, the old discards are unseen again. [own] Pass the AI only this view, not the game object, so cheating is impossible by construction.

## Useful numbers [own, from the deck]

| Value v | -1 | 0 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Chance a fresh card is v or less | 10% | 20% | 33% | 40% | 47% | 53% |

A given value shows up about 1 time in 15 (6.7%); a 0 1 in 10; a -2 1 in 30.

([BYP] says there is a 50% chance of a card below 5; the deck gives 46.7%.)

## Board value [own]

One function drives the hard player. Value each column, add them up, lower is better. `p = unseen copies of x / number of unseen cards`.

| Column | Value |
|---|---|
| Cleared, or three equal known | 0 |
| Two equal known x, one hidden | `2x + mu - 3*x*q` |
| Anything else | sum of known + `mu` per hidden |

`q` = chance the column gets completed. For x > 0 use `q = 1 - (1 - p) ** (2 * t)` (two cards seen per turn), `t = min(4, turns likely left)`, estimated as the smallest hidden count among all players. For x <= 0 use `q = p`: you will not complete it on purpose.

To judge a swap, place the card, apply column clearing, and compare the value. This handles negative columns automatically.

## Column rules

- Completing a column changes your score by minus the three cards' sum. Good for positive values, **bad for negatives**: three -2s are worth -6 and clearing them loses those 6. [BYP, PS; it is compulsory, see rules.md]
- A hidden third card beside a pair of x, filled with x: expected gain `2x + mu` [PRE]. For -2 that is only +1.1, while putting the -2 on another hidden card gains 7.1. [own]
- Replacing a known z with the third x: the column goes from `2x + z` to 0, so do it only if `2x + z > 0`, and compare with putting x elsewhere. [own]
- High pairs are worth keeping open: with one new card, a hidden third after a 12 pair is worth 2.4 points of expected bonus, after 8s 1.6, after 5s 1.0. [own]
- Collect sets of mid or high cards; keep negatives out of them. [BYP, PS]
- Clearing puts the value on top of the discard pile for the next player (rules.md). Hardly matters for high values; avoid leaving a low one if there is another equally good move. [own]

## Starting flips

- Flip two cards in the same column, to learn early whether it can be a set. [BYP, PS] The effect is small. [own]
- Easy: two random cards. Medium and hard: two in one random column.
- The highest pair starts round 1, but positions are unseen, so there is nothing to optimise there. [own]

## Take the discard?

- [PRE]: with a pure threshold, taking when the discard is 2 or less scored best (mean round score 14.9; t = 0 gave 16.0; t = 4 gave 17.9; above that it gets steadily worse).
- [BYP]: keep nothing of 5 or higher.
- A taken card must be used, so demand more of it than of a drawn card. [own]

## Keep the drawn card?

- Keep 4 or less; throw 5 or more. [BYP]
- Replacing a hidden card lowers expected score only if the card is below `mu`. [PRE]
- A 5 or more can still be worth keeping if it replaces something much higher or completes a column. [own]

## Which card to replace

- Among face-up cards, the highest one that is higher than the new card. [PRE]
- Otherwise a face-down card, if the new card is below `mu`. [PRE]
- Do not break up a positive pair unless the value function says so. [own]
- Early on, favour learning your cards over hurrying to swap out high ones. [BYP]

## Which card to flip (after throwing a drawn card away)

[own] In order of preference: a column whose one known card is high (chance of a pair), then an all-hidden column, then any. Avoid flipping the third card beside a negative pair if another choice exists.

## When to end the round

Ending with a positive score that is not strictly lowest doubles it (rules.md). Expected cost of that risk: `score * chance of failing`.

- Do not go out without a clear lead; [BYP] suggests about 12 points, and keeping about 3 cards face down for flexibility.
- You may end on purpose while not lowest if it pushes an opponent over 100 and you still win on totals. [BYP]
- A score of 0 or less carries no risk. [own, from the rules]
- **Stalling** [own]: with one hidden card left, swap drawn or taken cards onto face-up positions and the round does not end. This may cost a few points; accept it if the loss is smaller than `score * chance of failing`.
- **The game must finish** [own]: force any computer player to stop stalling after, say, 30 of its own turns in a round, otherwise computer-only games can loop.

Estimating an opponent's final score [own]: known cards + `mu` per hidden - 4 (the value of their one last turn). More opponents means a higher chance that one of them beats you.

## Playing the last turn

[own] Only the score counts now. Try every legal move and take the lowest expected result. No column potential (`q = p` for the hidden third). Throwing away and flipping does not change the expected score unless it can clear a column, so swap whenever that lowers it: any card below `mu` onto a hidden card, or onto the highest face-up card. [BYP] agrees: drop points, not column dreams.

If other players still have a turn after you, prefer the move that leaves them the worse discard.

## The three levels [own]

Numbers marked above keep their sources; the grouping into levels is a suggestion.

| Decision | Easy | Medium | Hard |
|---|---|---|---|
| Start flips | random | same column | same column |
| Take discard if | it is 0 or less | 2 or less, or completes a positive column, or replaces a card 5+ higher | it lowers board value by 2+ (hidden target: card 2 or less) |
| Keep drawn if | 5 or less | 4 or less, or completes a positive column, or replaces a card 5+ higher | best placement lowers board value by 1+ |
| Replace | highest face-up if higher, else random hidden | same, never breaking a positive pair | lowest board value over all 12 positions |
| Flip | random | column with a known card | preference order above |
| Columns | only by luck | sets of positive values | value function with `q` |
| End the round | whenever it happens | score <= 0, or score + 6 <= every opponent estimate; else stall | score <= 0, or chance of not being strictly lowest <= 25%; uses totals near 100 |
| Discard safety | none | none | among near-equal moves, do not give the next player a card that clears their column or is 0 or less |
| Deck memory | none (`mu` = 5) | face-up cards | full unseen count |

For the hard player's chance of failing: sample each opponent's hidden cards from `unseen` a few hundred times, subtract 4 per opponent, and count how often anyone is at or below your score. It is cheap and uses no hidden information.

Endgame on totals (hard): if the round can end the game (someone reaches 100), end it when you would have the lowest total even after doubling, and avoid ending it when you would not.

## Testing

Run many seeded computer-only games: every game finishes; hard wins clearly more often than easy (and check medium sits between). Swap seats between games, since starting order differs.

## What the game does now, and ideas for later

This section describes `ai.py`. Where it differs from the suggestions above, the code is what was kept after computer-only test games.

**Differences from the table**

- **Hard, starting cards:** two cards in different columns, not the same one. Medium uses the same column.
- **Hard, choosing a move:** takes the option with the lowest expected cost. There are no fixed margins (2+ or 1+).
- **Hard, ending a round:** adds `score * chance of failing` to the cost of ending, instead of a 25% limit. The chance comes from a normal curve, not from sampled hands.
- **Hard, last-turn gain:** an opponent's last turn is worth 60% of their highest card, not a flat 4.
- **Easy:** takes a discard of 2 or less, 70% of the time.
- **Stalling:** nobody holds a round open after 20 turns each (`MAX_TURNS`). Without a cap, two hard players could wait each other out for hundreds of turns.

**Measured on this version, 2 players, 200 games each:** hard beat easy 98%, hard beat medium 82%, medium beat easy 94%. In 8-player games hard's lead over medium was small: 19% of wins per hard seat against 17% per medium seat (66 games).

**Tried and left out:** three ideas for hard went in together: starting in one column, not leaving useful discards for the next player, and playing for the game total near 100. That version won only 41% of 700 two-player games against the simpler one. Which idea was to blame was not settled, and part of the gap came from a turn cap that applied to one side only.

**Ideas for later**

- Test those three ideas one at a time, with the same turn cap for both sides.
- Tune `PROGRESS`, the value of revealing a card.
- Tune hard for 4 to 8 players. Almost all testing was with 2.
- Weigh stalling against its real cost, so the cap is rarely needed.
