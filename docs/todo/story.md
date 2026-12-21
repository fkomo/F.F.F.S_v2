# Story: intro, intermezzos, outro

A run tells a simple story through short scenes without fighting: an intro before the first stage,
an intermezzo after each boss, and an outro after the last one. The stage order is in
[`game-design.md`](../game-design.md) section 3. The placeholder below is built (`story.gd`); the story isn't written.

## Where they play

| When | What | Leads to |
|---|---|---|
| New run | **Intro** | Ocean |
| Ocean boss down | Intermezzo 1 | Earth |
| Earth boss down | Intermezzo 2 | Clouds |
| Clouds boss down | Intermezzo 3 | Edge of space |
| Edge of space boss down | Intermezzo 4 | Space |
| Space boss down | Intermezzo 5 | Alien descent |
| Alien descent boss down | Intermezzo 6 | Alien wastes |
| Alien wastes boss down | Intermezzo 7 | Alien city |
| Alien city boss down | **Outro** | end of the run |

Each intermezzo is different and carries the story one step on. The player's ship flies off the top
of the screen first (`main._leave`), and the next stage starts with the ship repaired, keeping its
weapons and ammo.

## Placeholder until the story is written
All of them are the same placeholder, so the stage sequence can be built and played now:
- **Intro**: black screen, the game's title, then the first stage's name (OCEAN); fade in.
- **Intermezzo**: fade to black, the next stage's name for a few seconds, fade in on it.
- **Outro**: fade to black, THE END; any key starts a new run.
- Text in the HUD's pixel font (`pixui.gd`), centred; any key skips.

## Story
To write. A draft outline to start from, to keep or throw away:
- **Intro**: aliens strike Earth from the sea; one ship takes off to answer.
- **1-2**: the attack beaten off the coast, the ship chases the invaders inland.
- **3-4**: they flee upwards; the ship follows through the clouds to the edge of space.
- **5**: in space, the way to their world opens.
- **6-7**: down through the alien air, across the wastes, to the city they came from.
- **Outro**: the city's guardian falls; the ship turns home.

## Open questions
- Is the story told only in pictures, or with a few lines of text? Who speaks, if anyone?
- How long may an intermezzo be: about 5 to 15 s? Can it always be skipped?
- Drawn how: the game's own sprites moving over the stage backgrounds (cheap, matches the game),
  or full-screen pixel-art frames?
- Does the outro lead to a second, harder loop?

## Steps
- [x] Placeholder intro, intermezzo and outro, with the stage sequence (`story.gd`, `main._leave`).
- [ ] Write the story: one beat per intro, intermezzo and outro.
- [ ] Sketch each one, then build them one by one in place of the placeholder.
- [ ] Docs: `README.md`, `game-design.md`, `ui-design.md` for the text.
