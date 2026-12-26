# Balance of the lives and the loops

The story, the loops and the lives are built ([`story-design.md`](../story-design.md), [`game-design.md`](../game-design.md) sections 4 and 5), but
they were only ever played by scripts that can't die. Their numbers are a first guess until somebody plays them.

## Steps

- [ ] Play a whole first loop. Are 3 lives (`LIVES`) enough? Is a golden crate in one of three stages (`LIFE_DROP`) rare enough?
- [ ] Play the second one. Tougher hulls, stronger shields, faster fire, refits and escorts all come at once (`stages/loops.gd`): is it harder, or only
  longer?
- [ ] Set the numbers, and delete this file.

## Noticed

- An enemy's shield no longer comes back while its hull is being hit. With the gun alone that makes boss fights about 7 % shorter, those with the Vertigo,
  the Sunder and the Solstice 12 to 15 % (scripted, ten bosses).
- On the way into the second loop the Zenith says YOU CAN LOSE ONLY ONCE (`story/script.gd`). With three lives that isn't quite so.
