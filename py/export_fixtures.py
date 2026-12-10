"""Dump (fen, features) pairs for the ts parity test."""

import json

import chess as ch

from features import compute_features

board = ch.Board()
fixtures = []
positions = [
   ch.STARTING_FEN,
   "2kr2nr/1pp5/p2bq3/3p1b2/1n5p/N2NP3/PPP2PBP/R1BQ1RK1 w - - 3 18",  # the writeup's
   "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq - 0 2",  # fool's mate pending
   "r3k2r/p6p/8/8/8/8/P6P/R3K2R w KQkq - 3 9",  # sparse, both kings present
]
for fen in positions:
   board = ch.Board(fen)
   fixtures.append({"fen": fen, "features": compute_features(board)})

with open("../web/parity_fixtures.json", "w") as f:
   json.dump(fixtures, f)
print(f"{len(fixtures)} fixtures written")
