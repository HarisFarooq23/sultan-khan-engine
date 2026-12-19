<div align="center">

<a href="https://playmirsultan.vercel.app"><img src="docs/banner.svg" width="100%" alt="playMirSultan: sit across from Mir Sultan Khan. Made by GIKI Chess Club."></a>

<br><br>

<a href="https://playmirsultan.vercel.app/play"><img src="docs/btn-play.svg" alt="Play him now"></a>
<a href="https://playmirsultan.vercel.app/about"><img src="docs/btn-giki.svg" alt="Made by GIKI Chess Club"></a>
<img src="docs/btn-gm.svg" alt="Honorary Grandmaster 2024">

# He beat Capablanca. Then the world forgot him.<br>So we taught a machine to play like him.

**No app. No download. Just you, a board, and a man from Mitha Tiwana.**

</div>

---

## ♚ Wait. Who?

In the spring of **1929** a young man from the Punjab stepped off the boat in England. He had grown up on **Indian chess**, a different game: no castling, and pawns that never jump two squares. He was still new to the European rules.

That summer he won the **British Championship**.

Then he won it again. *And again.* Three titles in four attempts.

| | |
|:--|:--|
| **1928** | Wins the All-India Championship. Eight wins, one draw, zero losses. |
| **1929** | British Champion. |
| **1930** | Top board for England at the Hamburg Olympiad. On New Year's Eve, beats **Capablanca**. |
| **1931** | Beats **Tartakower** in a match. Beats **Rubinstein** and **Flohr** at the Prague Olympiad. Draws with **Alekhine**, the reigning world champion. |
| **1932** | British Champion. |
| **1933** | British Champion. Then he goes home, and gives up competitive chess. |
| **1966** | Dies in Sargodha, Pakistan. |
| **2024** | FIDE makes him an **Honorary Grandmaster**. Fifty-eight years late. |

His whole international career lasted **less than five years**.

We think that deserves more than a footnote. So we set up a board and sat him down at it. The other chair is yours.

---

## ♛ Exhibit A: New Year's Eve, 1930

**Hastings. Sultan Khan against José Raúl Capablanca, world champion from 1921 to 1927.**

He gives up his queen for two rooks, locks every door in the house, and watches the black queen pace up and down until there's nothing left.

<div align="center">
<img src="docs/capablanca.gif" width="880" alt="Animated replay of Sultan Khan beating Capablanca in 65 moves at Hastings, 31 December 1930">
</div>

<details>
<summary><b>Show me all 65 moves</b></summary>

```
1. Nf3 Nf6 2. d4 b6 3. c4 Bb7 4. Nc3 e6 5. a3 d5 6. cxd5 exd5 7. Bg5 Be7 8. e3 O-O
9. Bd3 Ne4 10. Bf4 Nd7 11. Qc2 f5 12. Nb5 Bd6 13. Nxd6 cxd6 14. h4 Rc8 15. Qb3 Qe7
16. Nd2 Ndf6 17. Nxe4 fxe4 18. Be2 Rc6 19. g4 Rfc8 20. g5 Ne8 21. Bg4 Rc1+
22. Kd2 R8c2+ 23. Qxc2 Rxc2+ 24. Kxc2 Qc7+ 25. Kd2 Qc4 26. Be2 Qb3 27. Rab1 Kf7
28. Rhc1 Ke7 29. Rc3 Qa4 30. b4 Qd7 31. Rbc1 a6 32. Rg1 Qh3 33. Rgc1 Qd7 34. h5 Kd8
35. R1c2 Qh3 36. Kc1 Qh4 37. Kb2 Qh3 38. Rc1 Qh4 39. R3c2 Qh3 40. a4 Qh4 41. Ka3 Qh3
42. Bg3 Qf5 43. Bh4 g6 44. h6 Qd7 45. b5 a5 46. Bg3 Qf5 47. Bf4 Qh3 48. Kb2 Qg2
49. Kb1 Qh3 50. Ka1 Qg2 51. Kb2 Qh3 52. Rg1 Bc8 53. Rc6 Qh4 54. Rgc1 Bg4 55. Bf1 Qh5
56. Re1 Qh1 57. Rec1 Qh5 58. Kc3 Qh4 59. Bg3 Qxg5 60. Kd2 Qh5 61. Rxb6 Ke7
62. Rb7+ Ke6 63. b6 Nf6 64. Bb5 Qh3 65. Rb8 1-0
```

</details>

---

## ♞ Exhibit B: he'd already done it once

**London, 28 April 1929.** Capablanca takes on **35 boards at once**. One of them is a newcomer called Sultan Khan, playing Black.

Capablanca has just grabbed a pawn with **24. Qxd5**. You are Sultan Khan. **What do you play?**

<div align="center">
<img src="docs/puzzle.png" width="440" alt="Chess puzzle, Black to move. White queen has just captured on d5; Black has a knight on e3.">
</div>

<details>
<summary><b>♟ I've got it. Reveal the move.</b></summary>

<br>

**24... Nxd5.** It's just a queen. He left it there.

Capablanca won 29 games that day and lost three. This was one of the three.

</details>

---

## ♜ How do you bottle a chess player?

Not by building the strongest engine on Earth. That exists, and it plays like nobody. We wanted the one that plays like **him**.

```mermaid
flowchart TD
    A([You make a move]) --> B{Did he ever reach<br/>this position?}
    B -- yes --> C[His opening book<br/>1,449 positions from his games]
    B -- no --> D{First five moves?}
    D -- yes --> E[His model lists sound moves<br/>his model picks one]
    D -- no --> F[His model asks:<br/>what would Sultan play?]
    C --> G{Blunder check}
    F --> G
    G -- passes --> H([He moves])
    G -- every idea fails --> I[Stockfish steps in]
    I --> H
    E --> H

    classDef ink fill:#0b0a09,stroke:#a37c40,color:#f0e8d7
    classDef gold fill:#a37c40,stroke:#0b0a09,color:#0b0a09
    class A,H gold
    class B,C,D,E,F,G,I ink
```

**1. His memory.** Every choice he made in the first ten moves of 215 recorded games. As White he opened 1.d4, 1.e4, 1.Nf3 and 1.c4 (49, 37, 18 and 5 times). In those positions the engine plays what *he* played.

**2. His instinct.** [Maia-2](https://github.com/CSSLab/maia2), a neural network built to predict *human* moves, retrained in two stages: first on **5,426 master games from 1920–40** so it breathes the air of his era, then on **his own games**.

**3. His sobriety.** Stockfish sits behind him with one job: to say *no*. It vetoes blunders, and the style still comes from the model.

### So does it work?

We locked away **30 of his games** (1,115 moves) that the model never trained on, then asked it: *what did he play here?*

| | Guessed his exact move |
|:--|:--|
| Plain Maia-2 | `█████████░░░░░░░░░░░` 47.1% |
| Trained on his era and his games | `██████████░░░░░░░░░░` 47.8% |
| **Trained, with the blunder check** | `██████████░░░░░░░░░░` **49.8%** |
| His opening book, where it applies | `███████████░░░░░░░░░` **56.6%** |

**Half the time, it finds the exact move he chose.** The gain over plain Maia-2 is modest, and we're not going to pretend otherwise. Our favourite finding is that taking the blunders *out* made the engine *more* like him. He simply didn't make many.

> [!NOTE]
> We measured those with Stockfish 19 as the blunder checker. The live server uses the much lighter Stockfish 11, which lands within a point of it.
>
> They also use the default settings, where a move is vetoed if it loses more than 20 points of winning chances. The **live site runs him at full strength**: anything worse than the best move by more than **1 point** is vetoed. Less mercy, and a little less 1930.

---

## ♝ What's waiting at the table

- **A home page you scroll like a comic**, inked in black, cream and ochre, ending on a map of Sargodha.
- **A pixel-art Sultan Khan** who tells you his life story while he dismantles your kingside.
- **Endings with drama.** Win, and it rains pieces. Lose, and your king topples as the moon comes up.
- **One setting: hardest.** There's no difficulty slider, because Capablanca didn't get one either.

<div align="center">

### [♟ &nbsp; Sit down. It's your move. &nbsp; ♟](https://playmirsultan.vercel.app/play)

</div>

---

## ♟ Under the board

```mermaid
flowchart LR
    You([Your browser]) --> V[The site<br/>static pages on Vercel]
    You -- moves + sign-in token --> R[The engine<br/>Python on Render]
    R --> O[Model<br/>ONNX Runtime]
    R --> S[Stockfish 11]
    You -- sign-in --> F[Google sign-in<br/>Firebase]
    You -- 1 you won, 0 he won --> D[(Firestore)]

    classDef ink fill:#0b0a09,stroke:#a37c40,color:#f0e8d7
    class You,V,R,O,S,F,D ink
```

The server remembers nothing: your browser sends the whole game with every move. It's all built to squeeze into a free server with **512 MB of memory and a tenth of a processor**.

| Where | What |
|:--|:--|
| [`engine_core.py`](engine_core.py) | The brain: book, model, blunder check |
| [`app.py`](app.py) | The web server and its small JSON API |
| [`model.onnx`](model.onnx) | The fine-tuned network |
| [`opening_book.json`](opening_book.json) | His 1,449 opening positions |
| [`firebase_auth.py`](firebase_auth.py), [`firestore.rules`](firestore.rules) | Sign-in checks and who may write results |
| [`web/`](web) | The playMirSultan site |

<details>
<summary><b>Run him on your own machine</b></summary>

<br>

You need Python 3.11 and a [Stockfish](https://stockfishchess.org/download/) program.

```bash
pip install -r requirements.txt
```

Then ask him for a move:

```python
import chess
from engine_core import Engine

sultan = Engine("path/to/stockfish")
move, why = sultan.choose(chess.Board())
print(move, why)
sultan.close()
```

He'll even tell you why, for example `book: Sultan Khan played ...`.

Or build the whole server with Docker, which compiles Stockfish 11 for you:

```bash
docker build -t sultan-khan .
docker run -p 7860:7860 sultan-khan
```

Playing through the server needs Google sign-in. The Python snippet above doesn't.

</details>

<details>
<summary><b>What gets saved when you play</b></summary>

<br>

When a game ends in a win or a loss: your Gmail address, your Google account name, and one digit, `1` if you won and `0` if he did. Draws and moves aren't saved. The site also counts page visits anonymously with Vercel Web Analytics.

</details>

<details>
<summary><b>"Waking up the engine server…"</b></summary>

<br>

He naps when nobody is playing. The first move after a quiet spell can take up to a minute, and the page keeps knocking until he answers.

</details>

---

## ♚ Credits

- **Games:** [BritBase](https://saund.co.uk/britbase/pgn/sultan-khan-viewer.html) (John Saunders) and [PGN Mentor](https://www.pgnmentor.com/files.html).
- **Model:** fine-tuned from [Maia-2](https://github.com/CSSLab/maia2) by CSSLab, University of Toronto. MIT licence, © 2024 CSSLab ([`LICENSE-maia2.txt`](LICENSE-maia2.txt)).
- **Blunder check:** [Stockfish 11](https://github.com/official-stockfish/Stockfish/tree/sf_11), GPL v3, compiled unmodified from the official source when the server image is built.
- **His life:** dates and results follow [Wikipedia](https://en.wikipedia.org/wiki/Sultan_Khan_(chess_player)) and BritBase. Sources disagree on his birth year (1903 or 1905), and "Mir" is a popular honorific rather than part of his name.

<br>

<div align="center">

<img src="web/img/giki-chess-club.webp" width="150" alt="GIKI Chess Club logo">

## Made by GIKI Chess Club

*We celebrate our greats for a moment, then let them fade into footnotes.*<br>
*This is our small push back.*

**[Play him](https://playmirsultan.vercel.app/play)** &nbsp;·&nbsp; **[Read his story](https://playmirsultan.vercel.app)** &nbsp;·&nbsp; **[About us](https://playmirsultan.vercel.app/about)**

</div>
