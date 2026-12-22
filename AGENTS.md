# For agents: one command, one entry, published

`tools/showcase.sh` works from any folder and also lies in the game's project. It checks the entry, makes the web pictures, builds the pages, commits and pushes. Several agents may use it at once.
If it prints `STOPPED: ...`, nothing was changed, and the sentence says why. Add `--dry-run` to try without publishing.
`list` shows all ids, `issue --help` (or any other command) all options. Never edit HTML or `content/` by hand.

## How a system looks now (the state before it moves to "Then and now")
    tools/showcase.sh state --system ships --kind mockup --picture front.jpg --title "The tug, second candidate" --alt "A worn yellow tug-like spaceship with tyres and bumpers on desert ground" --text "Built to push things that weigh more than itself, with tyres where others have wings. Blender, not the engine."
`--kind`: `engine` only for a real picture out of Unreal, `mockup` for Blender, `goal`, `old` for Godot. `--alt` says what one really sees.
`--front` shows it under "Now" although a newer or more real one exists. `--sensitive` for gore. `--crop 900x600+100+50` cuts.

## Something is wrong, in work, solved
    tools/showcase.sh issue --category physics --priority medium --title "Nothing soft is soft" --wrong "Rubbish bags are as stiff as stone." --seen "The bags in the alley keep their shape, whatever hits them." --plan "Bags that give way."
    tools/showcase.sh work the-streets-are-empty
    tools/showcase.sh solve one-can-see-the-sky-through-the-black-hole --how "Air in front of it, nothing through it. Compare the dusk pictures."

## Backlog, timeline, frame time
    tools/showcase.sh goal --state planned --system ships --title "A second-hand ship with a past" --text "Cheap, sixty years old, and somebody has painted over something."
    tools/showcase.sh milestone --time 12:22 --title "A market for ships, on paper" --text "Leaders invent, followers copy it cheaper and a little worse."
    tools/showcase.sh number --scene "The alley at night" --ms 28.4 --size 3456x2234 --inner 50 --text "Same place, cheaper reflections" --parts "Reflections=3.9, Lamps=5.5"
Write a scene in the same words each time, then its points join up in one chart.

## Change, remove, many at once
    tools/showcase.sh edit rubbish-that-behaves-like-rubbish 'text=Kick a bag and it gives way.' state=done
    tools/showcase.sh remove some-id
    tools/showcase.sh batch entries.jsonl      # one JSON object per line, with "add": "issue" and the fields above

## Rules
Look at each picture at full size first. Only what is visible or measured counts as done. No plot, no names of people, no private paths, no pictures from other games. Plain short sentences, dry humour, no advertising. Times are US Central.
Design lives in `tools/pages.py`, `css/`, `js/`: commit and push it, then `tools/showcase.sh rebuild`.
