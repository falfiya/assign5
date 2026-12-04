#import "@preview/board-n-pieces:0.9.0": *

= Assignment 5

By GLM 5.3-flash and Nicola Gannon #text(gray, size: 8pt)[_because let's be honest, GLM wrote the code. I just reviewed it and came up with the ideas. What even is the point of me anymore? What's the point of this all? Is my only meaningful role to be astonished by what it creates?_]

I won't write using AI. If GLM has something to say, it will write it like this:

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
  I'd like to note that GLM expresses an amusing personality; the above was left blank and it decided what to write on its own. I won't change it because it doesn't belong to me. Oh, the picture was my idea though, on the Chinese internet this is what GLM looks like apparently. GLM 5.3-flash has native vision capabilities, so I wonder if staring at the picture elicited a personality. What a strange world we live in...
]

== Part 1: Dataset and Evaluation

I like to play Chess so we're doing Chess! I won't wait for CSE 240 and so I'm doing it now. I also don't care about how inapplicable these models are. We're doing Chess. Lock it in, final answer. Yes Mr. Trebek, I'm sure #footnote[Stupid Jeopardy Joke]. My hope is to have two models which can evaluate positions. Then I can run this nifty trick I learned in a #link("https://www.youtube.com/watch?v=DZfv0YgLJ2Q")[YouTube Video] I watched once in high school. He called it Minimax. It left an impression as you can tell. Now finally 8 years later (christ), #strike[I'll implement] GLM will implement it. Hooray! Such satisfaction!

=== Dataset

https://huggingface.co/datasets/Lichess/standard-chess-games

There's a directory called `dataset/` where you can put some of the parquet files. They're huge. We take Lichess games, go through each position and extract features and labels.

What things are important in Chess? There are a lot of principles but among them are piece development, sound pawn structure, whether or not a piece is en prise, and king safety but how can we encode these things? Allow me to bring you to the table:

#table(columns: (45%, auto), stroke: none, inset: 0pt, column-gutter: 5pt)[
  #text(rgb("#069452"))[
  ==== ○ Piece Development
  ]
  Piece development follows standard principles of raising children: let them see the beautiful, wide world! In fact, they should, see as much of the board as possible. I've marked out my bishop on d6 with a green circle, showing that it can see 10 squares, itself included! It's very happy indeed!

  #text(red)[
    ==== ✗ Sound Pawn Structure
  ]
  I've found this one more difficult to define, but in general, you don't want isolated pawns like my poor pawn on h4.

  ==== En Prise
  A piece is En Prise when the opponent can take it and win material.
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

This board configuration doesn't have any pieces like that. But as we "discuss" this, more feature ideas come to mind:

==== Material Balance

In life one should make it a general rule to accumulate as much stuff as possible--the more stuff the better. Chess is the same. A rook and a pawn is better than a rook and no pawn, a queen is better than everything because she's simply so strong etc. etc. You want to have more material than your opponent. Out of anything, this most strongly corresponds to whether you're winning or losing.

==== King Safety → King Hideyness

Your king is a feeble old man and he does not want to see the light of day. He doesn't want to go outside and he would prefer the curtains drawn with only a cracked window for ventilation if he can manage. Therefore let's not let the world see the king, almost opposite our pieces.

= Citations

Stockfish 19, Typst, https://typst.app/universe/package/board-n-pieces/
GLM 5.3-spot hosted on fireworks.
https://www.youtube.com/watch?v=DZfv0YgLJ2Q
