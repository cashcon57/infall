# For agents: one command, one entry, published

`tools/showcase.sh` works from any folder and also lies in the game's project. It checks the entry, makes the web pictures, builds the pages, commits and pushes. Several agents may use it at once.
If it prints `STOPPED: ...`, nothing was changed, and the sentence says why. Add `--dry-run` to try without publishing.
`list` shows all ids, `issue --help` (or any other command) all options. Never edit HTML or `content/` by hand.

## How a system looks now (the state before it moves to "Then and now")
    tools/showcase.sh state --system ships --kind mockup --picture front.jpg --title "The tug, second candidate" --alt "A worn yellow tug-like spaceship with tires and bumpers on desert ground" --text "Built to push much heavier ships, with bumpers and tires along the hull. Blender render."
`--kind`: `engine` only for a real picture out of Unreal, `mockup` for Blender, `goal`, `old` for Godot. `--alt` says what one really sees.
`--video clip.mp4` adds a clip (published without sound; `--picture` is its still frame).
`--front` shows it under "Now" although a newer or more real one exists. `--sensitive` for gore. `--crop 900x600+100+50` cuts.

## Something is wrong, in work, solved
    tools/showcase.sh issue --category physics --priority medium --title "Soft objects are rigid" --wrong "Trash bags do not bend or deform." --seen "The bags in the alley keep their shape when hit." --plan "Soft-body bags."
    tools/showcase.sh work the-streets-are-empty
    tools/showcase.sh solve one-can-see-the-sky-through-the-black-hole --how "Air in front of it, nothing through it. Compare the dusk pictures."

## Plans and ideas: the roadmap
Not here. The list lives in the project: `tools/road.sh` there (add, move, step, list, mine, check). Its public part comes to roadmap.html by itself; `showcase.sh cards` is its last step.
A card that is in the game, or gets a new picture on the way, stands on the Progress page by itself. `--card ID` ties a state, issue or milestone to a card.

## Timeline, frame time
    tools/showcase.sh milestone --mark fixed --system sound --build 7 --title "Missing gunshot sounds" --text "When many guns fired at once, the newest shots were dropped. Now all of them can be heard."
    tools/showcase.sh number --scene "The alley at night" --ms 28.4 --size 3456x2234 --inner 50 --text "Same place, cheaper reflections" --parts "Reflections=3.9, Lamps=5.5"
With `--mode Beauty --target 30` the picture modes of a scene stand side by side. The newest three entries of the Progress page stand under "Latest" on the first page.
Write a scene in the same words each time, then its points join up in one chart.

## The Progress page (progress.html) writes itself
Every state, solved issue, finished card and marked milestone stands there. Nothing with a new picture can be published past it: the tool stops and says what is missing.
`--mark new|fixed|better|work|none` (milestones must have one; `work` needs a picture or a number; plans and orders are `none`), `--build 7` = "In the game since build 7", else `--where test|unseen|render|trailer`.
`--before ID` puts the older picture beside the new one. `--shows ID,ID` folds entries that are the same thing into one. `--release` makes a build a large heading. Clips: at most 8 MB, the tool shrinks them.
A solved issue shows its picture as "Before the fix"; if the picture is newer than the fix, `edit ID after=true`.

## The Gallery page (gallery.html)
Use finished pictures the lead has judged. New engine pictures appear below the seven featured pictures, newest first. Give the location with `--place "Drouth"`. Use `--no-gallery` for comparisons and `--sensitive` for graphic wounds. Use `--small` for a deliberate exception to the 1920-pixel engine minimum. Test scenes and path traced pictures have to say so in the text.

Add an existing engine picture with `tools/showcase.sh edit ID gallery=auto 'place=Drouth'`. Remove it from the gallery with `tools/showcase.sh edit ID gallery=off`. Both keep the existing image files.

## Change, remove, many at once
    tools/showcase.sh edit first-playtest 'text=Build 5, played with a trackpad.'
    tools/showcase.sh remove some-id
    tools/showcase.sh batch entries.jsonl      # one JSON object per line, "add": state, issue, number, milestone, system, edit, solve or remove
    tools/showcase.sh system trailer --name "Trailer" --after play      # adds, renames or moves an area

## Rules
Look at each picture at full size first. Only what is visible or measured counts as done. No plot, no names of people, no private paths, no pictures from other games. Style: see "How to write" below. Times are US Central.
Design lives in `tools/pages.py`, `css/`, `js/`: commit and push it, then `tools/showcase.sh rebuild`.

## How to write
The owner called the first texts "very AI-slop-like". Write like a developer's changelog, in plain American English:
- Title = the thing's ordinary name ("Smoke and steam that react to you", "Cut rocks do not fall apart"). No poetry, no riddles.
- Text = what it is or does, then its state. One to three sentences, then stop. Delete the last sentence if it only sounds good.
- **Never:** a punchline at the end; objects with feelings or opinions; "not X, but Y"; "It is X. It is also Y."; three-part lists for rhythm; paradoxes; "honest", "quiet", "somebody who"; one-word sentences for effect; jokes about the old version.
- Say fps, frame, screenshot, trash, gray, tires, "the black hole" (not "the Well").
- Specific beats clever. If there is no fact to add, write less.
- Read it aloud. If nobody would say it to a friend who asks what is new, rewrite it.
