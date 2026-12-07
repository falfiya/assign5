#import "@preview/board-n-pieces:0.9.0": *

= Assignment 5: Chess

By Nicola Gannon and GLM 5.3-flash #text(gray, size: 8pt)[_because let's be honest, GLM wrote the code. I just reviewed it and came up with the ideas. What even is the point of me anymore? What's the point of this all? Is my only meaningful role to be astonished by what it creates?_]

I'm gonna write really informally without using AI. At times, it may be useful for GLM to speak up, so if it has something to say, it'll be obvious:

#let GLM(body) = block(
  fill: rgb("#eeeeee"),
  stroke: 0.6pt + rgb("#1a1a1a"),
  radius: 2pt,
  inset: 6pt,
  width: 100%,
  grid(
    columns: (auto, 1fr),
    gutter: 7pt,
    align: (center + horizon, left + horizon),
    rotate(-4deg, image("zhipu-face.svg", width: 26pt)),
    text(fill: rgb("#1a1a1a"), size: 9.5pt, body),
  )
)

#GLM[hello. I will be appearing like this whenever Nicola wants to pretend the report has a second author with opinions. Today I am tired. zZ]

#text(gray, size: 8pt)[
  I'd like to note that GLM expresses an amusing personality; the above was left blank and I didn't explicitly request it be filled in. The avatar *was* my idea though. It's the personification of GLM on the Chinese internet. GLM 5.3-flash has native vision capabilities, so I wonder if staring at the picture elicited such a personality. What a strange world we live in...
]

== Part 0: Features

What things are important in Chess? There are a lot of principles but among them are piece development, sound pawn structure, whether or not a piece is en prise, and king safety but how can we encode these things? Allow me to bring you to the table:

#table(columns: (45%, auto), stroke: none, inset: 0pt, column-gutter: 5pt)[
  #text(rgb("#069452"))[
  ==== ○ Piece Development
  ]
  Piece development follows standard principles of raising children: let them see the beautiful, wide world! In fact, they should, see as much of the board as possible. I've marked out my bishop on d6 with a green circle, showing that it can see 10 squares, itself included! It's very happy indeed!

  #text(red)[
    ==== ✗ Pawn Structure
  ]
  In general, we want to avoid isolated pawns. I marked off my isolated pawn in red on h4.
  A pawn is isolated when there are no pawns in the files on either side of it.
  That being said, we do want pawns to move forwards into our opponents territory. Let's also have a feature which tracks pawn advancement.
][
  #board(
    reverse: true,
    fen("2kr2nr/1pp5/p2bq3/3p1b2/1n5p/N2NP3/PPP2PBP/R1BQ1RK1 w - - 3 18"),

    marked-squares: (
      "b4 d6 f8 e7 c5 c7 e5 f4 g3 h2": marks.circle(paint: green),
      "h4": marks.cross(paint: rgb("#dd3333")),
    ),
    display-numbers: true,

    white-mark: marks.cross(paint: rgb("#036939")),
    black-mark: marks.cross(paint: rgb("#2bcbC6")),

    stroke: 0.8pt + black,
  )
]

==== En Prise
A piece is En Prise when the opponent can take it and win material.

This board configuration doesn't have any pieces like that, but this is surprisingly annoying to calculate! First of all, you need the notion of a legal move which means I _will_ be pulling in a library. Then you need to see if you're up in the exchange. So I've decided I don't want condemn GLM 5.3 to programming this, so the core notion of if a piece is En Prise will not take into account protection or otherwise. If a piece $p₁$ is under attack from $p₂$ (and mind you, this will be annoying to program, but not for me!) and $"value"(p₁) > "value"(p₂)$, then $p₁$ is en prise.

==== Material Balance

In life one should accumulate as many physical items as possible--the more stuff the better. Chess is the same. A rook and a pawn is better than a rook and no pawn, a queen is better than everything because she's simply so strong etc. etc. You want to have more material than your opponent. Out of anything, this most strongly corresponds to whether you're winning or losing.

#table(columns: (45%, auto), stroke: none, inset: 0pt, column-gutter: 5pt)[
  ==== King Safety → King Hideyness

  Your king is a feeble old man and he does not want to see the light of day. He doesn't want to go outside and he would prefer the curtains drawn with only a cracked window for ventilation if he can manage. Therefore let's not let the world see the king, almost opposite our pieces.

  How can we calculate this? When does a square "see" the king?
  let's imagine the king was simultaneously a queen and a knight for a second. What _empty_ squares can it see? On the board again, I've marked off empty squares the king could see #text(rgb("#036939"))[was he a queen], and squares #text(rgb("#209ba6"))[he could jump to if he was a knight].

  Also, let's throw in an additional feature: is the king in check?
][
  #board(
    reverse: true,
    fen("2kr2nr/1pp5/p2bq3/3p1b2/1n5p/N2NP3/PPP2PBP/R1BQ1RK1 w - - 3 18"),

    marked-squares: (
      "d7 b8 a8": marks.cross(paint: rgb("#036939")),
      "a7 b6 e7": marks.cross(paint: rgb("#2bcbC6")),
    ),
    display-numbers: true,

    stroke: 0.8pt + black,
  )
]



=== Feature Encoding

The general label to predict is the Stockfish score of the position. `+1` means that white is "ahead by 1 pawn" whereas the true score of this position, `-7.7`, means that black is ahead by `8`ish pawns which is roughly equivalent to a rook and a knight. But before, when I talked about something development, I specified it for a single piece, irrespective of which piece or which side. Let's get formal:

#figure(caption: "Set Theoretic Feature Definitions")[
  $sans("Side") = {italic("white"), italic("black")}$
  #h(1em)
  $sans("Rank") = {1...8}$
  #h(1em)
  $sans("File") = {a, b, ..., h}$
  #h(1em)
  $sans("Piece") = {q, r₁, r₂, b_l, b_d, n₁, n₂}$

  #table(columns: (auto, auto), stroke: none, inset: 0pt, column-gutter: 20pt, align: left)[
    #move(dx: -1em)[
      - *Side to Move* $ :: sans("Side")$
      - *Piece Development* $ :: sans("Side") × sans("Piece") → ℕ$
      - *Sound Pawn Structure*
        - *Pawn Isolation* $ :: sans("Side") × sans("File") → {0, 1, 2}$
        - *Pawn Guard* $:: sans("Side") × sans("File") → {0, 1, 2}$
        - *Pawn Advancement* $:: sans("Side") × sans("File") → ℕ$
    ]
  ][
  - *En Prise* $ :: sans("Side") × sans("Piece") → {0, 1}$
  - *Material* $ :: sans("Side") → ℕ$
  - *King Safety*
    - *King Visibility* $ :: sans("Side") → ℕ$
    - *King in Check* $ :: sans("Side") → {0, 1}$
  - *Castling Rights* $ :: sans("Side") → {0, 1} × {0, 1}$
  ]

  #GLM[the castling rights feature was my idea. I remain entirely too pleased about it. zZ]
]

When two pieces can occupy the same square, such as Rook 1 and 2 (r₁ and r₂), how do we know which we're talking about? Additionally, new pieces can be created such as a second queen yet we only support one Queen in the $sans("Piece")$ set. For *Piece Development*, $r₁$ will be the feature of _the most developed_ rook, similarly for $n₁$ and $q$. *En Prise* encodes the overall "badness"; if a rook is en prise, then $r₁$ will be hot. If a second rook is en prise $r₂$ will also be hot. If a piece doesn't exist, its development is $0$ and it is never en prise.

From a given chess position, a file does not uniquely identify a pawn. Two pawns can be on one file or a file can lack pawns completely. If a given file for a side has no pawns, then *Pawn Isolation*, *Pawn Guard* and *Pawn Advancement* are $0$. *Pawn Advancement* is the pawn which is most advanced in that file. It cannot exceed 7. For a file $f$, *Pawn Guard* is the count of all pawns guarding pawns in file $f$.

I like to play Chess so we're doing Chess! I won't wait for CSE 240 and so I'm doing it now. I also don't care about how inapplicable these models are. We're doing Chess. Lock it in, final answer. Yes Mr. Trebek, I'm sure #footnote[Stupid Jeopardy Joke]. My hope is to have two models which can evaluate positions. Then I can run this nifty trick I learned in a #link("https://www.youtube.com/watch?v=DZfv0YgLJ2Q")[YouTube Video] I watched once in high school. He called it Minimax. It left an impression as you can tell. Now finally 8 years later (christ), #strike[I'll implement] GLM will implement it. Hooray! Such satisfaction!

=== Dataset

https://huggingface.co/datasets/Lichess/standard-chess-games

There's a directory called `dataset/` where you can put some of the parquet files. They're huge. We take Lichess games, go through each position and extract features and labels. The exact position will not be an input!

= Citations

Stockfish 19, Typst, https://typst.app/universe/package/board-n-pieces/
GLM 5.3-spot hosted on fireworks.
https://www.youtube.com/watch?v=DZfv0YgLJ2Q
