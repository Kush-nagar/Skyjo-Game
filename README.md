<p align="center">
  <img src="docs/images/banner.jpg" width="100%" alt="The word Skyjo in cream letters on a purple theatre stage, with three game cards and a golden trophy">
</p>

<h1 align="center">Skyjo</h1>

<p align="center">
  <b>A computer version of the card game Skyjo for 2 to 8 players.</b><br>
  Play against the computer, or with friends and family at one screen. The lowest score wins.
</p>

<p align="center">
  <a href="#download-and-play">Download and play</a> ·
  <a href="#how-a-turn-works">How a turn works</a> ·
  <a href="#scoring">Scoring</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#for-developers">For developers</a>
</p>

<p align="center">
  <img src="docs/images/play.gif" width="100%" alt="Animated clip of the game: you draw a minus 2 and place it, three computer players take their turns, then you take a 7 from the discard pile and a column of three 7s disappears">
</p>

> This is an unofficial fan project. It is not connected to or endorsed by the publisher of Skyjo. The name Skyjo belongs to its owner.

## Download and play

You need Windows and an internet connection for the first start. You don't need to know any programming.

1. **Install uv.** This free tool fetches everything the game needs, including Python. Open the Start menu, type `PowerShell`, open it, paste this line and press Enter:

   ```powershell
   winget install --id=astral-sh.uv -e
   ```

   If `winget` is not found, use the Windows installer line from the [uv website](https://docs.astral.sh/uv/getting-started/installation/).

2. **Download the game.** At the top of this page, click the green **Code** button, then **Download ZIP** (about 140 MB).

3. **Unpack it.** Right-click the ZIP file and choose **Extract All**. Starting the game from inside the ZIP doesn't work.

4. **Start it.** Open the unpacked `Skyjo-Game-main` folder (there may be a second one with the same name inside), then `skyjo-py`, and double-click `play.bat`. The first start takes a little longer, because the game's parts are downloaded.

**If something goes wrong**

- *"uv is not recognized"*: sign out of Windows and back in, then try again.
- *Windows asks whether to run the file*: it does this for files from the internet. Choose **Run** if you trust this project.

<details>
<summary><b>Mac and Linux</b></summary>
<br>

The game has only been tested on Windows. To try it elsewhere, install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run this in the project folder:

```sh
uv run --project skyjo-py python skyjo-py/main.py
```

</details>

## How a turn works

Everyone has 12 cards, face down, in 3 rows of 4. Your cards are your points, from **-2** to **12**, so you want low ones. Each player starts by turning over two of their own cards. In the first round the highest pair goes first. After that, whoever ended the last round starts.

On your turn, do **one** of the first three things below. The column rule then works by itself.

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/turn-take-discard.jpg" alt="You took the 7 from the discard pile and hold it over a face-down card"><br>
      <b>Take the open card.</b> Swap it for any of your cards, even a hidden one. You can't throw it away; until you place it, you may put it back.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/turn-draw-swap.jpg" alt="You drew a minus 2 and hold it over a face-down card"><br>
      <b>Draw a card and keep it.</b> Swap it for any of your cards.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/turn-draw-discard.jpg" alt="You threw away the 5 you drew, and your face-down cards glow because you must turn one over"><br>
      <b>Draw a card and throw it away.</b> Then you must turn over one of your hidden cards.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/three-of-a-kind.jpg" alt="Three 7s on top of each other light up under the words Three of a kind"><br>
      <b>The column rule.</b> Three equal face-up cards in a column go to the discard pile at once and no longer count. These three 7s are 21 points gone.
    </td>
  </tr>
</table>

The card you give away goes face up on the discard pile, where the next player can take it. The column rule doesn't count for rows. It also removes minus cards, which costs you their bonus.

## Scoring

- **The end of a round:** when all of one player's cards are face up, everybody else gets one more turn. Then all hidden cards are turned over and each player adds up what is left.
- **The risk:** whoever ended the round must have the lowest score alone. If somebody else has the same or less, the points of the player who ended it are doubled (only if they are above zero).
- **The end of the game:** points add up from round to round. When someone reaches 100, the game is over and the lowest total wins.

<p align="center">
  <img src="skyjo-py/docs/screenshots/round_results.jpg" width="85%" alt="Results of round 6: Leo 8 points, Mia 15, Nora 21, and You 32, marked times two, not lowest alone">
</p>

*Here "You" ended the round with 16 points, but Leo had only 8. So the 16 became 32, and the total passed 100.*

The full rules, with their sources, are in [rules.md](skyjo-py/docs/rules.md).

## Features

- **2 to 8 players**, in any mix of people and computer players. People share one screen and take turns.
- **Three levels of computer player:** easy, medium and hard. They only know what a person in their seat could see.
- **Help inside the game:** "How to play" explains the rules with pictures, and the places where a card may go light up.
- **Animated cards, music and sound effects**, each with its own volume.
- **Your choice of speed** for the computer players, plus full screen and a "less motion" setting.

A game can't be saved and continued later. Your players and settings are remembered.

<table>
  <tr>
    <td width="50%" valign="top"><img src="skyjo-py/docs/screenshots/setup.jpg" alt="Player setup with eight players, each set to person, easy, medium or hard"><br>Choose who is playing</td>
    <td width="50%" valign="top"><img src="skyjo-py/docs/screenshots/table_8.jpg" alt="The game table with eight players' cards around the two piles"><br>A table with 8 players</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="skyjo-py/docs/screenshots/last_turns.jpg" alt="A banner says Last turns: all of Leo's cards are face up, everybody else has one more turn"><br>The last turns of a round</td>
    <td width="50%" valign="top"><img src="skyjo-py/docs/screenshots/winner.jpg" alt="The winner screen with a golden trophy, confetti and the final scores"><br>The winner</td>
  </tr>
</table>

## Controls

| Do this | What happens |
|---|---|
| Click or drag | Click a card and then its new place, or drag it there |
| Tab, arrow keys, Enter | Play without a mouse |
| Hold Space | Speed up the computer players |
| Esc | Pause, or put the discard back |
| F11 | Full screen on and off |

## For developers

The game is written in Python with [pygame-ce](https://pyga.me/). With [uv](https://docs.astral.sh/uv/) installed, run these in the project folder:

```sh
uv run --project skyjo-py python skyjo-py/main.py                                  # play
uv run --project skyjo-py python -m unittest discover -s skyjo-py/tests -t skyjo-py  # run the tests
```

| Path | What is in it |
|---|---|
| `skyjo-py/` | The game. Its [README](skyjo-py/README.md) says which file does what |
| `skyjo-py/tests/` | Tests for the rules, the computer players, the sound files and the screens |
| `skyjo-py/docs/` | Rules, computer strategy, design notes and screenshots |
| `skyjo-py/assets/` | Pictures, fonts, music and sounds |
| `docs/images/` | Pictures for this page |
| `src/`, `bin/` | The older Java version, code only |

## The older Java version

Before the Python version there was a simpler one in Java, from 2024. It is for 2 to 5 people at one computer and has no computer players. It doesn't follow all the rules above: for example, a tie doesn't double the score. Its code is kept for reference, but it no longer runs as it is, because its card pictures were removed.

## Credits

- **Pictures and cards:** painted with OpenAI's image tool (GPT), then refined and partly rebuilt in Blender by Claude (AI), for this game.
- **Music:** composed for this game by Claude (AI).
- **Sounds:** Electric piano samples from jRhodes3 by Jeff Learman (<https://github.com/sfzinstruments/jlearman.jRhodes3d>), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), mixed and edited. Card sounds by Kenney. Other instruments by Versilian Studios and Karoryfer Samples. [Full list of sources](skyjo-py/assets/audio/NOTES.md).
- **Font:** Outfit by The Outfit Project Authors, [SIL Open Font License 1.1](skyjo-py/assets/final/fonts/OFL.txt).

The name Skyjo and the original card designs belong to their owner. The pictures in the Python version were made for this project. No licence has been chosen for the code yet.
