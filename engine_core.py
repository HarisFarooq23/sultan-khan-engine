"""Sultan Khan engine, hosted version: ONNX Runtime + python-chess + Stockfish, no PyTorch.

Same move choice as engine/sultan_khan.py:
  1. his opening book;  2. before move 6 out of book: Stockfish's sound moves, model's pick;
  3. otherwise the fine-tuned Maia-2 model's candidates;  4. Stockfish vetoes blunders.
"""
import json, math, os, random, threading

import chess, chess.engine, numpy as np, onnxruntime as ort

HERE = os.path.dirname(os.path.abspath(__file__))
ELO_CAT = 10            # Maia-2's ">=2000" rating bucket
MAX_CANDIDATES = 8
EARLY_PLY, EARLY_MULTIPV, EARLY_MARGIN = 10, 6, 10
# Stockfish effort is fixed in nodes (positions searched), not seconds, so the check is
# equally good on a slow shared server. ~60k nodes = about 0.06 s on a laptop core.
CHECK_NODES, EARLY_NODES = 60_000, 150_000
SF_HASH_MB = 16
PIECES = [chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN, chess.KING]
DEFAULTS = {"UseBook": True, "Temperature": 100, "MinProbability": 2,
            "BlunderCheck": True, "BlunderThreshold": 20}


def encode(board):
    """Maia-2's 18x8x8 input (same as maia2.utils.board_to_tensor)."""
    t = np.zeros((18, 8, 8), dtype=np.float32)
    for i, pt in enumerate(PIECES):
        for color, off in ((chess.WHITE, 0), (chess.BLACK, 6)):
            for sq in board.pieces(pt, color):
                r, c = divmod(sq, 8)
                t[i + off, r, c] = 1.0
    if board.turn == chess.WHITE:
        t[12] = 1.0
    for i, right in enumerate([board.has_kingside_castling_rights(chess.WHITE),
                               board.has_queenside_castling_rights(chess.WHITE),
                               board.has_kingside_castling_rights(chess.BLACK),
                               board.has_queenside_castling_rights(chess.BLACK)]):
        if right:
            t[13 + i] = 1.0
    if board.ep_square is not None:
        r, c = divmod(board.ep_square, 8)
        t[17, r, c] = 1.0
    return t


def mirror_move(u):
    flip = lambda s: s[0] + str(9 - int(s[1]))
    return flip(u[:2]) + flip(u[2:4]) + u[4:]


def win_pct(score):
    cp = score.score(mate_score=10000)
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


class Engine:
    def __init__(self, stockfish_path):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.enable_cpu_mem_arena = False   # lower peak memory on a 512 MB server
        self.sess = ort.InferenceSession(os.path.join(HERE, "model.onnx"), opts, providers=["CPUExecutionProvider"])
        with open(os.path.join(HERE, "moves.json")) as f:
            self.move_idx = {m: i for i, m in enumerate(json.load(f))}
        with open(os.path.join(HERE, "opening_book.json")) as f:
            self.book = json.load(f)
        self.sf_path = stockfish_path
        self.sf = None
        self.lock = threading.Lock()   # one Stockfish process, one position at a time
        self.rng = random.Random()

    def stockfish(self):
        if self.sf is None:
            self.sf = chess.engine.SimpleEngine.popen_uci(self.sf_path)
            self.sf.configure({"Threads": 1, "Hash": SF_HASH_MB})
        return self.sf

    def close(self):
        if self.sf:
            self.sf.quit()

    def model_probs(self, board):
        b = board if board.turn == chess.WHITE else board.mirror()
        legal = [m.uci() for m in b.legal_moves]
        e = np.array([ELO_CAT], dtype=np.int64)
        logits = self.sess.run(None, {"boards": encode(b)[None], "elo_self": e, "elo_oppo": e})[0][0]
        z = logits[[self.move_idx[u] for u in legal]]
        p = np.exp(z - z.max()); p /= p.sum()
        if board.turn == chess.BLACK:
            legal = [mirror_move(u) for u in legal]
        return sorted(zip(legal, p.tolist()), key=lambda t: -t[1])

    def vet(self, board, cands, o):
        if not o["BlunderCheck"]:
            return cands, "", None
        sf = self.stockfish()
        limit = chess.engine.Limit(nodes=CHECK_NODES)
        best = sf.analyse(board, limit)
        best_move = best["pv"][0].uci() if best.get("pv") else None
        best_wp = win_pct(best["score"].pov(board.turn))
        infos = sf.analyse(board, limit, multipv=len(cands), root_moves=[chess.Move.from_uci(u) for u, _ in cands])
        wp = {i["pv"][0].uci(): win_pct(i["score"].pov(board.turn)) for i in infos if i.get("pv")}
        if best_move in wp:
            best_wp = max(best_wp, wp[best_move])
        thr = o["BlunderThreshold"]
        allowed = [(u, w) for u, w in cands if u in wp and best_wp - wp[u] <= thr]
        vetoed = [f"{u} (-{best_wp - wp[u]:.0f}%)" for u, _ in cands if u in wp and best_wp - wp[u] > thr]
        return allowed, (f" | vetoed {', '.join(vetoed)}" if vetoed else ""), best_move

    def pick(self, cands, t):
        if t <= 0:
            return max(cands, key=lambda c: c[1])[0]
        return self.rng.choices([u for u, _ in cands], [w ** (1 / t) for _, w in cands])[0]

    def choose(self, board, options=None):
        """Returns (uci move or None, [explanation lines]). Thread-safe."""
        o = {**DEFAULTS, **{k: v for k, v in (options or {}).items() if k in DEFAULTS}}
        o["BlunderThreshold"] = min(max(int(o["BlunderThreshold"]), 1), 100)
        o["Temperature"] = min(max(int(o["Temperature"]), 0), 200)
        log = []
        if not any(board.legal_moves):
            return None, log
        with self.lock:
            t = o["Temperature"] / 100
            if o["UseBook"]:
                entry = self.book.get(board.epd())
                if entry:
                    cands = [(m, float(c)) for m, c in entry.items() if chess.Move.from_uci(m) in board.legal_moves]
                    if cands:
                        allowed, note, _ = self.vet(board, cands, o)
                        if allowed:
                            mv = self.pick(allowed, 1.0)
                            log.append(f"book: Sultan Khan played {', '.join(f'{m} x{int(c)}' for m, c in cands)}{note} -> {mv}")
                            return mv, log
                        log.append(f"book moves all vetoed{note}; using the model")
            probs = self.model_probs(board)
            if board.ply() < EARLY_PLY and o["BlunderCheck"]:
                infos = self.stockfish().analyse(board, chess.engine.Limit(nodes=EARLY_NODES), multipv=EARLY_MULTIPV)
                scored = [(i["pv"][0].uci(), win_pct(i["score"].pov(board.turn))) for i in infos if i.get("pv")]
                if scored:
                    top = max(w for _, w in scored)
                    p = dict(probs)
                    cands = [(u, max(p.get(u, 0.0), 1e-4)) for u, w in scored if top - w <= EARLY_MARGIN]
                    mv = self.pick(cands, t)
                    tot = sum(w for _, w in cands)
                    listing = ", ".join(f"{u} {w / tot:.0%}" for u, w in sorted(cands, key=lambda c: -c[1]))
                    log.append(f"early: out of book before move 6; sound moves by preference: {listing} -> {mv}")
                    return mv, log
            floor = o["MinProbability"] / 100
            cands = [(m, p) for m, p in probs if p >= floor][:MAX_CANDIDATES] or probs[:1]
            allowed, note, fallback = self.vet(board, cands, o)
            top = ", ".join(f"{m} {p:.0%}" for m, p in probs[:4])
            if allowed:
                mv = self.pick(allowed, t)
                log.append(f"model: {top}{note} -> {mv}")
            else:
                mv = fallback or probs[0][0]
                log.append(f"model: {top}{note} -> all candidates lose; Stockfish's {mv}")
            return mv, log
