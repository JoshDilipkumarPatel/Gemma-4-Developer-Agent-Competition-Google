# Media Guide — telling the story visually

The writeup can carry images and video. This file says which asset goes where, in what
order, and what to say over the top if you record.

---

## 1. Assets you have

| # | file | size | what it shows |
|---|---|---|---|
| — | `submission/card.png` | 1600 × 900 | **Card / thumbnail.** Local screen rising 5/10 → 7/10 against leaderboard falling 0.17 → 0.08 |
| 1 | `submission/figures/fig1-four-defects.png` | 1600 × 940 | The four instrument defects, one card each |
| 2 | `submission/figures/fig2-guard-calibration.png` | 1600 × 900 | **Strongest figure.** 12-turn / 270 s / 480 s ceilings against 40 runs |
| 3 | `submission/figures/fig3-topology-invariance.png` | 1600 × 880 | Seven arms, five tasks resolving |
| 4 | `submission/figures/fig4-retrieval-pollution.png` | 1600 × 760 | `.adk_exec_*.py` at 0.518 above the real file at 0.383 |
| 5 | `submission/figures/fig5-authentic-baseline.png` | 1600 × 820 | Reconstruction vs authentic artifact, nine rows |

**Placement is already written into** `submission/WRITEUP-DESCRIPTION-WITH-FIGURES.md` **— five
image references at the right section boundaries.**

**Upload order matters if the editor assigns IDs:** upload **fig5** first (it sits highest),
then **fig1, fig3, fig2, fig4**. If the editor lets you drop images inline, paste the text
first and insert each image at its marker.

---

## 2. The two-image version

If five feels heavy, keep these two and drop the rest:

1. **fig2 — guard calibration.** The only figure that generalises beyond this competition:
   a plausible safety limit would have deleted 17 of 25 working solutions.
2. **fig5 — authentic baseline.** The one that shows the work was real: nine parameters where
   our reconstruction disagreed with the recovered bytes.

**fig1 only makes sense next to the prose; fig3 and fig4 are supporting detail.**

---

## 3. Video — 50 seconds, screen capture, no face

Kaggle writeups embed video by link (YouTube/Vimeo). Record with OBS or PowerPoint
screen-record at 1920 × 1080. You are narrating a screen; nothing needs to be filmed.

| time | on screen | say |
|---|---|---|
| 0:00–0:06 | card.png | "Thirty-three arms on a 31B agent. Our local score went up. Our leaderboard score went down." |
| 0:06–0:16 | fig1 | "Four defects in the instrument we were using to choose those arms. This one is the worst: 52 of 129 reference patches pass on our laptop. 127 pass in the official container." |
| 0:16–0:28 | fig2 | "So we stopped trusting intuition about budgets. Across forty runs — median 192 seconds, 19 calls — a 12-turn ceiling would have destroyed 17 of the 25 solutions that worked. We had been one review comment away from shipping that." |
| 0:28–0:38 | fig3 | "Five topologies. Three agents, a critic, a verifier, a fine-tune, a retrieval skill. The same five tasks resolved every time. The bottleneck was never the coordination." |
| 0:38–0:48 | fig5 | "Then we recovered the archive that actually scored 0.17. Every parameter we had reconstructed was wrong. The prompt was 2,088 characters, not 2,567 — and it came with an analyzer instruction none of our six reconstructions had." |
| 0:48–0:54 | card.png | "So the next submission isn't another idea. It's the same bytes, twice, to find out what the number actually means." |

**Total 54 seconds.** Any longer and a reviewer stops.

**Do not claim a score improvement in the narration.** The video and the paper must agree:
the competitive result is 0.17 and its reproducibility is unknown.

---

## 4. Screenshots that are genuine artefacts, not decoration

These are real captures worth including if you want proof rather than diagrams:

| screenshot | what to capture | why it lands |
|---|---|---|
| **Submissions table** | Kaggle UI showing refs 57078077 / 58128019 / 58224009 at 0.17 / 0.12 / 0.08 | the decline is real, not asserted |
| **`submission-limits` output** | `Submissions today: 0, Lifetime: 4, Remaining today: 1` | proves one-a-day, which justifies the two-day protocol |
| **The recovered tree** | `Expand-Archive` output listing the six files | the artifact exists and has six files, including `analyzer.md` |
| **A panel run** | `[6/10] instance=rich_3470 exit=1 [test failed (agent)]` lines | shows what a screen actually prints |
| **GOLD MATCH line** | `requests_6592  GOLD MATCH  579` | the measurement fix, visible |

**The submissions table is the single most persuasive screenshot in the project.** It is the
one image a reader cannot argue with.

---

## 5. Order of operations

1. Save the writeup text from `WRITEUP-DESCRIPTION-WITH-FIGURES.md`.
2. Upload the five figures at their markers.
3. Set the card image to `card.png`.
4. If recording video: build it from the six-row shot list above, upload to YouTube as
   **unlisted**, paste the link at the top of the description.
5. Preview the whole page once — tables are the risk, not images.

**Do not let the page become a gallery.** Five figures and one video is already generous for a
competition writeup; every additional image lowers the density of the argument.
