"""Web server for the hosted Sultan Khan engine.

Serves the chessboard page and a small JSON API. The game itself lives in each
visitor's browser (a list of moves), so the server keeps no per-player state.
The engine handles one position at a time; other requests wait their turn.
Playing needs Google sign-in; finished games are saved as {email, result}
(plus the Google account name; see firebase_auth.py).

  PORT=7860 STOCKFISH=/usr/local/bin/stockfish python app.py
"""
import json, os, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import chess, chess.pgn

import firebase_auth as fa
from engine_core import Engine

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", 7860))
ALLOWED_ORIGINS = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",")]
MAX_BODY = 32 * 1024
MAX_PLY = 600
ENGINE = Engine(os.environ.get("STOCKFISH", "/usr/local/bin/stockfish"))
UCI_RE = re.compile(r"\b[a-h][1-8][a-h][1-8][qrbn]?\b")


def sanify(line, board):
    def conv(m):
        try:
            mv = chess.Move.from_uci(m.group(0))
            return board.san(mv) if mv in board.legal_moves else m.group(0)
        except ValueError:
            return m.group(0)
    return UCI_RE.sub(conv, line)


def board_from(moves):
    if not isinstance(moves, list) or len(moves) > MAX_PLY:
        raise ValueError("bad move list")
    board = chess.Board()
    for u in moves:
        mv = chess.Move.from_uci(str(u))
        if mv not in board.legal_moves:
            raise ValueError(f"illegal move {u} at ply {board.ply()}")
        board.push(mv)
    return board


def state(board, human):
    legal = {}
    for mv in board.legal_moves:
        legal.setdefault(chess.square_name(mv.from_square), []).append(mv.uci())
    status, result = "playing", None
    outcome = board.outcome(claim_draw=True)
    if outcome:
        status, result = outcome.termination.name.lower(), outcome.result()
    game = chess.pgn.Game.from_board(board)
    eng = "Sultan Khan (engine)"
    game.headers.update(Event="Casual game", Site="Sultan Khan engine",
                        White="You" if human == "white" else eng, Black="You" if human == "black" else eng)
    sans, b = [], chess.Board()
    for mv in board.move_stack:
        sans.append(b.san(mv)); b.push(mv)
    return {"fen": board.fen(), "turn": "white" if board.turn else "black", "legal": legal,
            "check": chess.square_name(board.king(board.turn)) if board.is_check() else None,
            "san": sans, "moves": [m.uci() for m in board.move_stack],
            "status": status, "result": result, "pgn": str(game)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def cors(self):
        origin = self.headers.get("Origin")
        if "*" in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", "*")
        elif origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def reply(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.cors()
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self.reply(200, f.read(), "text/html; charset=utf-8")
        if path == "/api/options":
            from engine_core import DEFAULTS
            return self.reply(200, {**{k: DEFAULTS[k] for k in ("BlunderCheck", "BlunderThreshold", "Temperature", "UseBook")},
                                    "savingResults": fa.saving_enabled()})
        if path == "/health":
            return self.reply(200, {"ok": True})
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > MAX_BODY:
                return self.reply(413, {"error": "request too large"})
            req = json.loads(self.rfile.read(n) or b"{}")
            human = req.get("human") if req.get("human") in ("white", "black") else "white"
            moves = req.get("moves", [])
            board = board_from(moves)
            moves = [m.uci() for m in board.move_stack]
            human_color = chess.WHITE if human == "white" else chess.BLACK
            if self.path == "/api/state":
                if moves:                                   # the empty starting board is public
                    fa.verify_token(self.headers.get("Authorization"))
                return self.reply(200, state(board, human))
            if self.path == "/api/engine":
                user = fa.verify_token(self.headers.get("Authorization"))
                gid = fa.check_gid(req.get("gid"))
                if board.is_game_over(claim_draw=True):
                    return self.reply(200, {"move": None, "log": [], **state(board, human)})
                if board.turn == human_color:
                    raise ValueError("it is your move, not the engine's")
                if not fa.verify_sig(user["uid"], gid, human, moves[:-1], req.get("sig")):
                    return self.reply(403, {"error": "this game was not played against the engine"})
                mv, log = ENGINE.choose(board, req.get("options") or {})
                log = [sanify(l, board) for l in log]
                san = board.san(chess.Move.from_uci(mv))
                board.push_uci(mv)
                sig = fa.sign(user["uid"], gid, human, moves + [mv])
                return self.reply(200, {"move": mv, "moveSan": san, "log": log, "sig": sig, **state(board, human)})
            if self.path == "/api/result":
                user = fa.verify_token(self.headers.get("Authorization"))
                gid = fa.check_gid(req.get("gid"))
                signed = moves[:-1] if (moves and board.turn != human_color) else moves   # up to the last engine move
                if not fa.verify_sig(user["uid"], gid, human, signed, req.get("sig")):
                    return self.reply(403, {"error": "this game was not played against the engine"})
                outcome = board.outcome(claim_draw=True)
                if outcome and outcome.winner is None:
                    return self.reply(200, {"saved": False, "reason": "draws are not recorded"})
                if outcome:
                    result = 1 if outcome.winner == human_color else 0
                elif req.get("resign") is True:
                    result = 0
                else:
                    raise ValueError("the game is not over")
                if not fa.saving_enabled():
                    return self.reply(503, {"error": "result saving is not configured on the server"})
                new = fa.save_result(user["uid"], user["email"], user["name"], gid, result)
                return self.reply(200, {"saved": new, "result": result,
                                        **({} if new else {"reason": "this game was already recorded"})})
            self.reply(404, {"error": "not found"})
        except fa.AuthError as e:
            self.reply(401, {"error": str(e)})
        except (ValueError, json.JSONDecodeError) as e:
            self.reply(400, {"error": str(e)})
        except Exception as e:
            self.reply(500, {"error": f"{type(e).__name__}: {e}"})


if __name__ == "__main__":
    ENGINE.stockfish()
    print(f"Sultan Khan engine ready on port {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
