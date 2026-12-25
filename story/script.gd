extends RefCounted
## Everything that is said between the stages (docs/story-design.md), and over which picture. story.gd plays it.
##
## A scene belongs to the stage it leads to: SCENES[loop - 1][stage]. It is one picture after another (pictures.gd),
## each with its lines: [who, text], or [who, {"whole": .., "hurt": .., "torn": ..}] by the state of the ship, and a third
## value for what happens as the line ends: "static" (the radio breaks up), "light" (everything goes white). From the third
## time round on the second one's scenes play again, but for those the third list has of its own.
## A line may take two rows of the box, 64 letters each; three at the most.

const TITLE := "F.F.F.S"
const SUBTITLE := "A PIXEL DAMAGE SHOOTER"

# Who speaks: the colour of their frame and name (portraits: story/<name>.png), and how high their voice blips (x)
const CAST := {
	"WREN": {"color": Color("73eff7"), "pitch": 1.25},
	"LIGHTHOUSE": {"color": Color("ffcd75"), "pitch": 0.9},
	"ZENITH": {"color": Color("ff7ae8"), "pitch": 0.45},
	"RECORDER": {"color": Color("a7f070"), "pitch": 1.1},
}

const SCENES := [{
	"OCEAN": {"night": [
		["LIGHTHOUSE", "Wren, this is Lighthouse. Lights are falling into the sea. Hundreds of them."],
		["WREN", "I see them. That's no meteor shower. They're slowing down."],
		["LIGHTHOUSE", "Every squadron on the coast is gone. You're the only one who got off the ground."],
		["WREN", "Then I'd better not miss."]]},
	"EARTH": {"star": [
		["WREN", "Their star is down. The sea is boiling around it."],
		["LIGHTHOUSE", {"whole": "And not a scratch on you. How?",
			"hurt": "You're trailing smoke, and there's nobody left who could patch you up.",
			"torn": "Wren, half of your ship is missing. Are you still flying that?"}],
		["LIGHTHOUSE", "That was only the first one. The others have reached land. They're going for the towns."],
		["WREN", "On my way."]]},
	"CLOUDS": {"town": [
		["LIGHTHOUSE", "The crystal is falling to pieces. People are coming out of the cellars."],
		["WREN", "It was burning the town down, street by street. Not any more."],
		["LIGHTHOUSE", "Don't land yet. Something black has blotted out the sun, and it's full of bombs."],
		["WREN", "I'm climbing."]]},
	"EDGE OF SPACE": {"dusk": [
		["WREN", "I shot both of its wings off. It still came after me."],
		["LIGHTHOUSE", "They fell into open water. You bought us the night."],
		["WREN", "They don't come from the sky, Lighthouse. They come from above it."],
		["LIGHTHOUSE", "Your ship wasn't built for that, Wren."],
		["WREN", "Neither was I."]]},
	"SPACE": {"orbit": [
		["WREN", "It was one long knot. I couldn't untie it, so I cut it."],
		["LIGHTHOUSE", "I can hardly hear you. How far up are you?"],
		["WREN", "Far enough. It's quiet here. I can see the whole coast. I can see your light."],
		["LIGHTHOUSE", "What else do you see?"],
		["WREN", "A ring, bigger than a city. They're coming out of it like bees."]]},
	"ALIEN DESCENT": {"gate": [
		["LIGHTHOUSE", "If you go through that ring, I lose you. Nobody will hear you on the other side."],
		["WREN", "Keep the light on for me."],
		["LIGHTHOUSE", "I always do. Good luck, W--", "static"],
		["ZENITH", "YOU AGAIN."]]},
	"ALIEN WASTES": {"moons": [
		["WREN", "Lighthouse, if you can hear this: I'm through. The sky is red, and there are two moons."],
		["WREN", "No. Nobody can hear this."],
		["ZENITH", "WE HEAR YOU."],
		["WREN", "Good. Then hear this: I'm coming."]]},
	"ALIEN CITY": {"wreck": [
		["WREN", "There's a wreck in the sand. One of ours."],
		["WREN", "No. It's mine. It has my number on the tail."],
		["RECORDER", "If you find this, you're me. I broke their heart, and the day began again without me."],
		["RECORDER", "Break it. And when the light comes, don't run from it. Fly into it."],
		["WREN", "... Understood."]]},
}, {
	"OCEAN": {"heart": [
		["WREN", "The heart is breaking. It's over."],
		["ZENITH", "IT IS NEVER OVER. WHEN WE LOSE, THE DAY BEGINS AGAIN."],
		["ZENITH", "WE CAN LOSE EVERY DAY. YOU CAN LOSE ONLY ONCE."],
		["WREN", "Then I'd better not lose.", "light"]],
		"night": [
		["LIGHTHOUSE", "Wren, this is Lighthouse. Lights are falling into the sea. Hundreds of them."],
		["WREN", "I know. I've been here before. And this time, so have they."]]},
	"EARTH": {"star": [
		["WREN", "One star down. They're going for the towns next. The crystal first."],
		["LIGHTHOUSE", "How can you know that?"],
		["WREN", "You told me. The last time it was today."]]},
	"CLOUDS": {"town": [
		["WREN", "New paint, new guns. They've been busy since the last time."],
		["LIGHTHOUSE", {"whole": "The last time? They landed a few hours ago. Did you hit your head?",
			"hurt": "The last time? Your ship is full of holes, Wren. Did one of them go through your helmet?",
			"torn": "The last time? Wren, there's more hole than ship. Did they get your head as well?"}],
		["WREN", "It's been a long day."]]},
	"EDGE OF SPACE": {"dusk": [
		["LIGHTHOUSE", "Both wings, straight into the sea. You bought us the night, Wren."],
		["WREN", "You say that every time."],
		["LIGHTHOUSE", "Every time?"],
		["WREN", "Never mind. I'm going up."]]},
	"SPACE": {"orbit": [
		["LIGHTHOUSE", "What do you see up there?"],
		["WREN", "The ring. The same ring, with twice the guards."],
		["LIGHTHOUSE", "The same as what?"],
		["WREN", "I'll tell you tomorrow. If there is one."]]},
	"ALIEN DESCENT": {"gate": [
		["LIGHTHOUSE", "If you go through that ring, I lose you."],
		["WREN", "You'll find me again. You always do."],
		["LIGHTHOUSE", "What do you mean, alw--", "static"],
		["ZENITH", "YOU REMEMBER."]]},
	"ALIEN WASTES": {"moons": [
		["ZENITH", "TURN BACK. EVERY DAY YOU BREAK US, WE BUILD BETTER."],
		["WREN", "I noticed. I was getting bored."]]},
	"ALIEN CITY": {"wreck": [
		["RECORDER", "If you find this, you're me. I broke their heart, and--"],
		["WREN", "I know. I took your advice. It works."],
		["WREN", "Same city. Same heart. More guns."]]},
}, {
	"OCEAN": {"heart": [
		["ZENITH", "AGAIN. AND AGAIN. AND AGAIN. DO YOU NOT GET TIRED?"],
		["WREN", "Your heart takes longer to heal every time. I've been counting."],
		["ZENITH", "..."],
		["WREN", "I thought so.", "light"]],
		"night": [
		["LIGHTHOUSE", "Wren, this is Lighthouse. Lights are falling into the--"],
		["WREN", "Hundreds of them. I know. Put the kettle on, Lighthouse. This won't take long."]]},
}]


## What leads to `stage` in this loop: picture -> its lines.
static func scene(stage: String, loop: int) -> Dictionary:
	for i in range(mini(loop, SCENES.size()) - 1, -1, -1):
		if SCENES[i].has(stage):
			return SCENES[i][stage]
	return {}


## The words of a line; lost: the share of the ship's pixels that is gone.
static func words(line: Array, lost: float) -> String:
	if line[1] is String:
		return line[1]
	return line[1]["whole" if lost < 0.03 else "hurt" if lost < 0.35 else "torn"]
