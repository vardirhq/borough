---
name: sindri
description: Work on Borough, a Sindri game: scenes and prefabs are JSON, behaviour is Decay, interface is Weave. Use before changing any file in this project, to learn the shapes from the engine and to check and look at every change.
---

A game made with the Sindri engine. Everything in it is a file: there is no
hidden editor state, so you change the game by editing files, and the
`sindri` command tells you whether the change works and shows you what it
did. If the Sindri editor has this project open, it picks up what you
change, the open scene included; if that scene has unsaved edits there, the
editor asks its user before reading your version.

## Where things belong

- **Scenes and prefabs** (`*.scene`, `*.prefab`) are JSON: entities with a
  stable `id`, an optional `parent`, a `transform_3d` and `components`
  keyed by type name (`sindri.sprite`, `sindri.physics2d.collider`, ...).
  A second component of one kind is a named part: `sindri.light2d#halo`.
- **Behaviour** is Decay, in `scripts/*.decay`, attached to an entity by a
  `sindri.script` component naming the file (`source`) and the script in it
  (`script`).
- **Interface styling** is Weave, in `*.weave` stylesheets.
- **`sindri.toml`** names the project, its main scene and its other scenes.
- Pictures go in `textures/`, fonts in `fonts/`.

## Learn the shapes from the engine, never from memory

Sindri is not in your training data the way older engines are, and a guess
is usually a field the engine silently ignores. Ask the binary, which answers
for the engine you are building against:

```bash
sindri capabilities                 # what can be asked
sindri capabilities components      # every component: fields, defaults, meanings
sindri capabilities scene           # JSON Schema for a .scene (prefab: .prefab)
sindri capabilities decay           # the script API, with types
sindri capabilities decay-language  # the language itself
sindri capabilities weave           # every style property
sindri capabilities decay-guide     # how to write Decay, with examples: read before the first script
sindri capabilities weave-guide     # how to write Weave: selectors, cascade, layout, animation
```

`.sindri/scene.schema.json` and `.sindri/prefab.schema.json` are the same
schemas, so an editor validates scenes as you write them. After upgrading
Sindri, write them again with `sindri capabilities scene >
.sindri/scene.schema.json` (and `prefab`).

## Find your way without reading everything

Scenes are long files. Ask about them instead of reading them whole:

```bash
sindri project overview                       # scenes, prefabs, scripts, components in use
sindri scene outline --scene main             # a scene as a tree, one line an entity
sindri entity find --component sindri.sprite  # or --name, --script, --prefab, --scene
sindri entity show --id player                # one entity exactly as written
sindri asset uses --asset textures/hero.png   # everything naming a file, before moving it
```

## Write Decay and Weave against the engine

```bash
sindri script api Physics                     # one name in the API, with its members
sindri script check --file draft.decay        # compile a draft against this project
sindri style match --selector ".hud .button"  # what a selector reaches
sindri style show --id score                  # why an element looks as it does
```

## Check, then look

After every change:

```bash
sindri project check --format json
```

reads every scene, prefab, script and stylesheet as a run does and reports
each problem with a stable `code`, its file, and its line or entity. Fix all
errors before going on; `ok` is false while any remain.

A clean check is not a working game. Play it and look:

```bash
sindri play run --steps "wait:1 hold:D wait:0.5 release:D shot:moved" --track player --format json
sindri render capture --out shot.png --steps "wait:1"
```

`play run` plays headless at a fixed 60 steps a second with scripted input
(`sindri help` lists the steps) and reports the shared board, where each
`--track`ed entity ended up, and what scripts printed and failed, by frame.
`shot` steps and `render capture` write pictures: open them and check that
what you meant is on the screen.

## Keep

- Entity ids stable: scripts, parents and prefab overrides name entities by
  them.
- `editor` blocks as they are; they are the editor's, and runtimes ignore
  them.
- Scenes in their canonical form: the editor writes them back byte for byte,
  so your diffs and its saves do not fight.

## Without a shell

`sindri mcp install` registers it with your agent (`--client claude`,
`claude-desktop`, `cursor`, `vscode` or `codex`). `sindri mcp` serves the
same commands as read-only MCP tools
(`project_check`, `play_run`, `capture`, `capabilities`), answering with the
same JSON and with pictures inline.
