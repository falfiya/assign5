import sqlite3
from collections.abc import Iterable
from dataclasses import astuple, fields
from pathlib import Path
from types import TracebackType

from ply import Ply

_SCHEMA = (Path(__file__).parent / "ply_format.sql").read_text()
COLUMNS: tuple[str, ...] = tuple(f.name for f in fields(Ply))
_INSERT_STMT = (
   f"insert into ply ({', '.join(COLUMNS)}) values ({', '.join(['?'] * len(COLUMNS))})"
)

class PlyDB:
   def __init__(self, path: str | Path) -> None:
      """
      Create and initialize the database if not exists. Otherwise, load it.
      """
      # gotcha: sqlite3 creates file so check beforehand
      new = not Path(path).exists()
      self._conn = sqlite3.connect(path)
      if new:
         self._conn.executescript(_SCHEMA)
      self._validate()

   def _validate(self) -> None:
      actual = tuple(
         row[1] for row in self._conn.execute("select * from pragma_table_info('ply')")
      )
      if actual != COLUMNS:
         raise ValueError(
            f"schema drift between ply_format.sql and Ply:\n"
            f"  sql    = {actual}\n  python = {COLUMNS}"
         )

   def insert_many(self, plies: Iterable[Ply]) -> None:
      self._conn.executemany(_INSERT_STMT, (astuple(p) for p in plies))

   def commit(self) -> None:
      self._conn.commit()

   def close(self) -> None:
      self._conn.close()

   def __enter__(self) -> PlyDB:
      return self

   def __exit__(
      self,
      exc_type: type[BaseException] | None,
      exc: BaseException | None,
      tb: TracebackType | None,
   ) -> None:
      if exc_type is None:
         self._conn.commit()
      self._conn.close()
