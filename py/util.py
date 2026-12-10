def clamp(x: float, lo: float, hi: float) -> float:
   return max(lo, min(hi, x))


def lichess_game_id(url: str) -> str:
   """'https://lichess.org/game/PHuNIiWHajKh' -> 'PHuNIiWHajKh'."""
   return url.rsplit("/", 1)[-1]
