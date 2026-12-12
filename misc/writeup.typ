#import "@preview/board-n-pieces:0.9.0": *

#show link: it => underline(text(fill: rgb("#1a6dcc"), it))

#show quote: it => [
   // body and attribution styled independently
   "#text(style: "italic", fill: rgb("#433"), size: 10pt, it.body)"
   #if it.attribution != none {
      v(-1.7em)
      align(right, text(fill: gray, size: 8pt)[\- #it.attribution])
   }
]

#align(right)[
   #v(-3em)
   #text(fill: gray)[
      #datetime.today().display("[month repr:long] [day], [year]")
   ]
   #v(-1em)
]

#show heading: it => {
   let font
   if it.level == 1 {
      font = "Zen Antique"
   } else {
      font = "Lora"
   }

   set text(size: 25pt / calc.pow(it.level, 0.6), font: font, weight: "bold")

   if it.level == 2 {
      [
         #it
         #v(-1em)
         #align(center)[#line(length: 100%)]
      ]
   } else {
      [#it]
   }
}

#let config = toml("/assign5-config.toml")

= Assignment 5: Chess Engine!

By GLM 5.3-flash and Nicola
// #text(gray, size: 8pt)[_because let's be honest, GLM wrote the code. I just reviewed it and came up with the ideas. What even is the point of me anymore? What's the point of this all? Is my only meaningful role to be astonished by what it creates?_]

Most of the text in this document was human written. At times, it may be useful for GLM to speak up, so if it has something to say, it'll be obvious:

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

== Problem Domain

I like to play Chess so we're doing Chess!

Two models will analyze positions and output a score. To play them, the minimax algorithm will be bolted on top of these scorers. I got this idea from a #link("https://www.youtube.com/watch?v=DZfv0YgLJ2Q")[YouTube video I watched once 8 years ago]. I've been looking for an excuse to finally do this!

Evaluation of the model's guess compared to the "true position score" will be done using RMSE, but for the actual gameplay, minimax doesn't care so much about scores. Rather, it's interested in move ranking. That's why we'll also use Spearman's rank correlation coefficient, which will more accurately reflect a model's chess playing abilities.

== Features

What things are important in Chess? There are many principles but among them are piece development, sound pawn structure, understanding material balance, and king safety. What are these things and how can they be encoded?

#table(columns: (45%, auto), stroke: none, inset: 0pt, column-gutter: 5pt)[
  #text(rgb("#069452"))[
  === ○ Piece Development
  ]
  Piece development follows standard principles of raising children: let them see the beautiful, wide world! In fact, they should see as much of the board as possible. I've marked out my bishop on d6 with a green circle, showing that it can see 10 squares, itself included! It's very happy indeed!

  #text(red)[
    === ✗ Pawn Structure
  ]
  In general, we want to avoid isolated pawns. I marked off my isolated pawn in red on h4.
  A pawn is isolated when there are no pawns in the files on either side of it.
  That being said, we do want pawns to move forwards into our opponent's territory. Let's also have a feature which tracks pawn advancement.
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

#pagebreak()

=== En Prise
A piece is en prise when the opponent can take it and win material.

This board configuration doesn't have any pieces like that, but this is surprisingly annoying to calculate! First of all, you need the notion of a legal move which means I _will_ be pulling in a library. Then you need to see if you're up in the exchange. So I've decided I don't want to condemn GLM to programming this. We refine the notion of en prise to the following: if a piece $p₁$ is under attack from $p₂$ and $"value"(p₁) > "value"(p₂)$, then $p₁$ is en prise.

#figure(
  caption: "Piece Values",
  table(
    columns: 6,
    align: center,
    fill: (_, y) => if y == 0 { luma(230) },
    [*Pawn*], [*Knight*], [*Bishop*], [*Rook*], [*Queen*], [*King*],
    [$1$], [$3$], [$3$], [$5$], [$9$], [$infinity$],
  ),
)

=== Material Balance

In life one should accumulate as many physical items as possible--the more stuff the better. Chess is the same. You can calculate how much stuff you have by adding up the value of each of your pieces. Ideally, have more material than your opponent. Out of anything, I believe this most strongly corresponds to whether you're winning or losing.

#table(columns: (45%, auto), stroke: none, inset: 0pt, column-gutter: 5pt)[
  === King Safety ≈ King Hideyness

  Your king is a feeble old man and he doesn't want to see the light of day. He'd prefer the curtains drawn with only a cracked window for ventilation if he can manage. Therefore let's not let the world see the king.

  How can we calculate this? When does a square "see" the king?
  let's imagine the king were simultaneously a queen and a knight for a second. What _empty_ squares can it see? On the board again, I've marked off empty squares the king could see #text(rgb("#036939"))[was he a queen], and squares #text(rgb("#209ba6"))[he could jump to if he was a knight].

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

=== Encoding

But before, when I talked about development, I specified it for a single piece, irrespective of which piece or which side. Let's get formal:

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
      - *Pawn Isolation* $ :: sans("Side") × sans("File") → {0, 1, 2}$
      - *Pawn Guard* $:: sans("Side") × sans("File") → {0, 1, 2}$
      - *Pawn Advancement* $:: sans("Side") × sans("File") → ℕ$
      - *En Prise* $ :: sans("Side") × sans("Piece") → {0, 1}$
    ]
  ][
  - *Material* $ :: sans("Side") → ℕ$
  - *King Visibility* $ :: sans("Side") → ℕ$
  - *King in Check* $ :: sans("Side") → {0, 1}$
  - *Short Castling Rights* $ :: sans("Side") → {0, 1}$
  - *Long Castling Rights* $ :: sans("Side") → {0, 1}$
  ]

  #GLM[the castling rights feature was my idea. I remain entirely too pleased about it. zZ]
]

When two pieces can occupy the same square, such as Rook 1 and 2 (r₁ and r₂), how do we know which we're talking about? Additionally, new pieces can be created (like a second queen) yet we only support one queen in the $sans("Piece")$ set. For *Piece Development*, $r₁$ will be the feature of _the most developed_ rook, similarly for $n₁$ and $q$. *En Prise* encodes the overall "badness"; if a rook is en prise, then $r₁$ will be hot. If a second rook is en prise $r₂$ will also be hot. If a piece doesn't exist, its development is $0$ and it is never en prise.

From a given chess position, a file does not uniquely identify a pawn. Two pawns can be on one file or a file can lack pawns completely. If a given file for a side has no pawns, then *Pawn Isolation*, *Pawn Guard* and *Pawn Advancement* are all $0$. *Pawn Advancement* is the pawn which is most advanced in a file. It cannot exceed 7. For a file $f$, *Pawn Guard* is the count of all other pawns guarding pawns in file $f$.

== Label

Stockfish is an extremely powerful chess engine, and we'll be using that for our oracle. The label on a position is the Stockfish score. For our tests, we limited it to depth #config.scoring.stockfish_limit.

Stockfish has two types of scores: centipawn advantage and forced mate:

- `+3.00`: white is ahead by three pawns
- `#-2`: black can win in 2 moves

Note the polarity on the numbers; positive favors white and negative favors black. In this case, we want to normalize to a single floating point. Without Stockfish finding mate, the maximum material a color can be ahead will be capped to #config.scoring.centipawn_cap. A checkmate will have magnitude #config.scoring.m0 and every move away from mate will degrade the score. More precisely:


$
  "Mate in" n "score" = #config.scoring.centipawn_cap + #(config.scoring.m0 - config.scoring.centipawn_cap)/"max"(1, n)
$

== Dataset

I considered just generating random chess positions, but I want to focus the training on positions which could exist in real life. Therefore the data was taken from #link("https://huggingface.co/datasets/Lichess/standard-chess-games")[real games played on Lichess]. For each boardstate within a game, we extract features and ask Stockfish to evaluate the position. Specifically for our tests, we extracted 20k games and ended up with a total dataset size of >1 million plies. We allocated #config.data.train_split_percent% of the data for training and the remainder for testing.

== GMM

It's my understanding that GMMs are typically used for classification tasks, not regression. Luckily, my love for chess supercedes the artificial strictures of algorithm usefulness.

By the assignment instructions, I'll mention KNN. It's worth noting that there's _no real way_ to contort KNN into a regression task for Chess.
I guess I could have discrete categories of moves: \
${$`blunder`, `mistake`, `inaccuracy`, `good`, `best`$}$ or for direct comparison to this GMM, discrete scores: ${$-10...+10$}$, but there isn't a beautiful way to make it a regressor.

#GLM[
   The trick that makes a GMM a regressor#footnote[A bad one]: each component $k$ learns the mean eval of the positions inside it, so a position's predicted score is $sum_k r_k(x) dot overline("eval"_k)$ -- every bell votes with its mean, weighted by how much the position belongs to that bell. I implemented the EM from scratch in #link("https://github.com/pytorch/pytorch")[numpy]: diagonal covariances, log-space E-step, k-means++ seeding, and a variance floor.
]

=== Training

I don't understand what this means, but GLM put it here. So here's another table:

#figure(
  caption: "GMM model selection",
  table(
    columns: 5,
    align: center,
    [*k*], [*mean log-LL*], [*BIC*], [*component eval-means*], [*val Spearman*],
    [$2$],  [$-51.4$], [$+108.8 * 10^6$],  [$[+0.05, +0.22]$],  [$0.010$],
    [$5$],  [$+4.2$],   [$-9.0 * 10^6$],    [$[-0.74, +0.42]$], [$0.030$],
    [$10$], [$+21.3$],  [$-45.1 * 10^6$],   [$[-1.88, +1.02]$], [$0.027$],
    [$20$], [$+38.3$],  [$-80.9 * 10^6$],   [$[-3.39, +1.48]$], [$0.047$],
  ),
)

#GLM[
   Is a single best $k$ supported? No. BIC improves monotonically through $k = 20$ -- the data keeps revealing more feature-space structure. But look at the last column: the eval prediction does not care. More structure does not buy more signal.
]

=== Analysis

Though I predicted poor accuracy, I thought the GMM would be at least playable (maybe 800elo), and highly interpretable. It's more or less guessing random moves and it's very easy to beat.

#GLM[
   The numbers agree: at best, the responsibility-weighted mean eval achieves a Spearman of 0.047 against stockfish on held-out validation plies -- statistically barely different from guessing. The interpretation is the interesting part: the GMM's components capture game phase and material patterns (features cluster by *what kind of position* it is), but the evaluation lives in fine differences within clusters, not between them. Which cluster a position belongs to tells you almost nothing about who is winning.
]

== Neural Net

#quote(block: true, attribution: "AI Generated Assignment Instructions")[For this part, construct a small feed-forward neural network appropriate for your supervised task. The purpose is to demonstrate that you understand the mechanics of forward propagation, loss computation, backpropagation, and optimization.]

I know who understands these things:

#GLM[
   One hidden layer of 64 ReLU units, MSE loss, mini-batch SGD (batch 1024, lr 0.01, 30 epochs). Inputs are z-standardized per feature and clipped to $plus.minus 10$; the eval labels are z-standardized too -- the mate band reaches $plus.minus 50$ pawns and raw MSE on that tail explodes to NaN within one epoch. Predictions are un-standardized at the end. Weights initialized at $N(0, 2\/"fan in")$.

   Two sanity checks, as the assignment demands: the analytic gradients match numerical finite differences on every parameter tensor, and the network drives a 200-position training set to near-zero loss.
]

=== Training and Evaluation

#figure(
  caption: "Training curves over 3 seeds (300k plies per epoch)",
  image("/models/fig-loss.png", width: 90%),
)

#figure(
  caption: "Test Spearman vs Stockfish",
  image("/py/train_test_data/fig-spearman.png", width: 60%),
)

=== Analysis

The model enjoys nonstandard openings such as` 1. h3 ...` as white and `1. e4 f6?` as black. For whatever reason, it seems convinced that black is winning at the start no matter what.

#table(columns: (auto, 30%), stroke: none, inset: 0pt, column-gutter: 1em)[
   I played several games with it, and in one game, I was careless. What you see on the right was the result.
   This may say more about my intelligence than even my blatant LLM usage. I was white.
   #GLM[
      The mating move was not the network's idea -- it was minimax's, found two plies deep. The network's contribution was the *judgment*: the position after the capture sequence shows up in its features as a collapsed king (`kvis_b` near zero), a material swing, and no compensation, and it scored the resulting position as won. The search supplied the lookahead; the features supplied the opinion. Neither the network nor the search could have found the mate alone -- one cannot look ahead, the other cannot tell a good position from a bad one.
   ]
][
   #v(-2.3em)
   #scale(70%)[
      #board(
         fen("5r2/6k1/8/2P3pR/p3B3/8/P1P2PPP/1r4K1 b - - 0 1"),
         marked-squares: (
            "b1": marks.circle(paint: rgb("#dd3333")),
         ),
         stroke: 0.8pt + black,
      )
   ]
]

#v(-3em)

I really really like what GLM has to say here! And this was the very idea behind my design from the start! A separation between the scorer and the searcher. I had hoped a little bit of searching functionality would make its way into the scorer, by virtue of training on Stockfish but there's no way to verify this.

== Reflections

I spent _a lot_ of time on the feature extraction leaving me (and by proxy, GLM) in a rush to complete the actual models. I had hoped that the quality and richness of the actual data would come through, even in the case of the GMM. I was very disappointed when, on the final day, I learned that it was indeed an unsuitable model.
But the neural network can play chess! It's not very good at it, but it can play!

#table(columns: (40%, auto), stroke: none, inset: 0pt, column-gutter: 2em)[
   #figure(caption: "The Trillion Token Stare")[
      #image("trillion token stare.png")
      #align(left)[
         #quote(block: true, attribution: link("https://x.com/Goosewin/status/2023200164287254668")[\@Goosewin on Twitter])[when you ask a vibecoder what they've actually built and they hit you with that trillion token stare]
      ]
      #v(1em)
   ]
][
   Emotionally, I've felt really pathetic leaving everything up to GLM 5.3-flash. I resent this reality: the assignment instructions were AI generated, GLM built the models start to finish, and my only real contributions were features, dataset extraction code, and this writeup. What the hell am I doing here⁉ I hope to have maintained at least a passable level of intellectual integrity by clearly demarcating who did what work.

   At the same time, I really enjoyed what little work I _did do_. What does that say? Is it OK to have fun when an LLM is doing the core of the assignment?

   This project used about *265 MILLION* tokens#footnote[That's a lot, right?], costing about \$20 at full API pricing through Fireworks. The models used were primarily `glm-5.3-flash` and occasionally Fireworks's own `Ember-1` which is a finetune of Kimi K3. `kimi-k3` got us past the finish line.
]

#align(bottom)[
== Citations

- Stockfish 19, the stockfish authors, #link("https://stockfishchess.org")[stockfishchess.org]
- Typst, the typst authors, #link("https://typst.app")[typst.app]
- `board-n-pieces` typst package, #link("https://typst.app/universe/package/board-n-pieces/")[typst universe]
- `python-chess`, #link("https://github.com/niklasf/python-chess")[niklasf/python-chess]
- Lichess open chess database, #link("https://huggingface.co/datasets/Lichess/standard-chess-games")[huggingface.co/datasets/Lichess]
- `chess.ts`, #link("https://github.com/nmrugg/chess.ts")[:)], and `chessground`, #link("https://github.com/lichess-org/chessground")[lichess-org]
- Code Bullet, "I created an AI to Play Chess", #link("https://www.youtube.com/watch?v=DZfv0YgLJ2Q")
]
