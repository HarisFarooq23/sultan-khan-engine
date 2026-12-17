# Play Sultan Khan

A chess engine in the style of **Sultan Khan** (1905–1966), the self-taught player from
Mitha Tiwana, Punjab, who won the British Championship in 1929, 1932 and 1933.

## How it plays
1. **His opening book**: 1,449 positions from the first 10 moves of his 215 recorded games.
2. **Early opening, out of book** (first 5 moves each side): Stockfish lists the sound moves and
   the model picks among them.
3. **After that**: a [Maia-2](https://github.com/CSSLab/maia2) model fine-tuned on 5,426 master games
   from 1920–40 and then on his own games. It predicts which move he would choose.
4. **Blunder check**: Stockfish 11 vetoes any candidate that gives up more than 20 points of winning
   chances compared with the best move. The style still comes from the model.

On 30 of his games held back from training, the engine's top choice (with the blunder check)
matches the move he actually played 49.8% of the time, against 47.1% for plain Maia-2.

## Credits and licences
- **Games**: [BritBase](https://saund.co.uk/britbase/pgn/sultan-khan-viewer.html) (John Saunders) and
  [PGN Mentor](https://www.pgnmentor.com/files.html).
- **Model**: fine-tuned from Maia-2 by CSSLab, University of Toronto. MIT licence, © 2024 CSSLab
  (see `LICENSE-maia2.txt`).
- **Stockfish 11**: GPL v3. Compiled unmodified from the official source
  (https://github.com/official-stockfish/Stockfish/tree/sf_11) when the image is built. Version 11 is
  used because it needs ~40 MB of memory instead of ~300 MB; on his 1,115 test moves its blunder-check
  decisions match Stockfish 19's closely (49.3% vs 49.9% agreement with his actual moves).
