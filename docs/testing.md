# Build and test

Use Python 3.10 or newer, [Marrow 0.3.26](https://github.com/MarrowMC/marrow/releases/tag/v0.3.26)
with its matching SDK, and [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26).
The compiler version comes from the Marrow runtime's release manifest. The
commands below use Bash on Linux. Run them from the repository root.

## Build editable layers and verify the result

```bash
export MARROW_HOME="$HOME/.local/share/marrow/runtimes/0.3.26"
export MARROW_SDK="$MARROW_HOME/sdk"
export MARROW_LIB="$MARROW_HOME/lib/libmarrow.so"
export BLOOD_TOOLCHAIN=0.0.26
export PATH="$HOME/.blood/bin:$MARROW_HOME/bin:$PATH"
export BLOOD_CC="$HOME/.local/bin/clang-blood"  # or the local Blood-compatible compiler
run=$(mktemp -d)
out="$run/verified"
tools/blood.sh
tools/blood.sh --engine native --release
python3 tools/verify.py "$out"
```

If your compiler includes the sanitizer runtimes, also run
`tools/blood.sh --engine native --release --asan` and
`tools/blood.sh --engine native --release --ubsan` separately. VM-only mode
cannot run tests that use host effects. The shell script creates
a temporary workspace with copies of the SDK packages. It runs Blood check,
lint and tests without writing into the SDK.

The verifier compares the notices, checks the six sprite hashes, runs
strict wiring, texture and sandbox checks, and runs the tests with Marrow.
It builds the code and asset layers with `marrow pack --no-shrink`, checks
every ZIP member against its editable original, extracts both layers and
compiles only their contents. The final inspection verifies the digest,
mod identity, game version and absence of content definitions.
`verified.json` records the results.

The code layer contains the Blood source, manifests and license notices.
The ZIP contains only the six sprites. To make your own build, extract both
layers into one directory, change the source or artwork as needed, and
substitute that directory for `$out/unpacked` below. For a source checkout
you can make the same edits under [mod](../mod). When changing the original
art, update the relevant notices and your own asset checks.

```bash
marrow fuse "$out/unpacked" --mc 26.4.1 --compile --release --no-export-content \
  --check-sides --sandbox --allow-input-write -o "$run/local.clot"
marrow inspect "$run/local.clot" --content --json
```

Only the code and asset layers in `$out/layers` belong to the distribution.
The verifier also prepares separate disposable test packs. Keep them and
all logs, screenshots and native binaries outside the playable package.

## Capabilities

| Capability | Use |
| --- | --- |
| Input | Read the pointer and route presses, drags, releases and scrolls on the crafting screen. |
| Hud | Read the open menu and unlocked displays. Draw item icons, sprites, tooltips and exclusion rectangles. |
| WorldRead | Verify the connected world, dimension, health and game mode. |
| MenuWrite | Queue a standard placement request for the selected unlocked display in the open crafting menu. |

The Marrow sandbox requires `--allow-input-write` for menu actions. The
playable code has one menu write call site. It does not send synthetic
inventory clicks, set items, execute commands or use a custom packet.
Recipe matching is cached by world, book revision and input pattern.
Rendering and mouse events drive the selector. There is no tick task.

## Unit and adverse cases

The Blood tests cover all 511 nonempty 3×3 footprints, including reflected
patterns, and compare 4,096 deterministic overlapping ingredient graphs
against an exhaustive matcher. Another 2,048 examples split output gains
across inventory stacks and check altered counts, components and items.
Simulated menu tests exercise rejections, stale recipe and screen IDs,
world changes, cursor capacity, timeouts, spares, input chords and fake
slots. Marrow's general-purpose block fuzzer finds zero blocks in this
client mod. The menu tests provide the relevant coverage.

## Live game requirements

Use Marrow Fleet with an installed 0.3.26 runtime and Minecraft 26.4.1.
Each job needs a new output directory. The examples use a Fleet host ID
available to you. Both player aliases refer to disposable test characters.
The scenarios **clear inventory, replace blocks, and can restart the test
server**. Use only Fleet's isolated worlds.

```bash
export FLEET_HOST=your_test_host
python3 tests/multiplayer.py "$run/cases"

polymorph_fleet() {
  marrow-fleet run --hosts "$FLEET_HOST" --marrow-runtime 0.3.26 --timeout 900 "$@"
}

polymorph_replay() {
  local case_name=$1 job=$2
  shift 2
  polymorph_fleet --kind multiplayer --mp-width 960 --mp-height 540 \
    --client "Amber=$run/cases/$case_name-Amber.json" \
    --server-forbid-log TRAP_ --server-forbid-log SVC_ERR_ \
    --server-forbid-log QUARANTINE --server-forbid-log CMD_EXEC_FAIL \
    --out-dir "$run/$job" "$@"
  python3 tools/audit.py "$run/$job" --scenario "$run/cases/$case_name"
}
```

### Standalone client and controls

`test-server.clot` contains the example recipes and a startup marker. It
has no client code or inventory hooks. The verifier adds the recipe data
from [tests/probe](../tests/probe/data) to [tests/server](../tests/server)
and stages the result in `$out/server-only`. The example below runs the
same server recipes first with zero client mods, then with just the selector.

```bash
polymorph_replay control control --mod "$out/server-only" --client-mod none \
  --server-expect-log "CHOICE_DATA ready"
polymorph_replay standalone selected --mod "$out/server-only" \
  --client-mod "$out/unpacked" --server-expect-log "CHOICE_DATA ready"
polymorph_replay transactions transactions --mod "$out/server-only" \
  --client-mod "$out/unpacked" --server-expect-log "CHOICE_DATA ready"
polymorph_replay pressure pressure --mod "$out/server-only" \
  --client-mod "$out/unpacked" --server-expect-log "CHOICE_DATA ready"
polymorph_replay vanilla vanilla --vanilla-server --client-mod none
polymorph_replay vanilla vanilla-selector --vanilla-server --client-mod "$out/unpacked"
```

Use the compiled `$out/test-server.clot` and `$out/polymorph.clot` in place
of the corresponding directories when running on the same native target.
Use directories for cross-platform compilation.

In the conflict control, three dirt produce six blue dye after one ordinary
pickup and a shift-click. On an unmodified Minecraft server, three oak logs
produce twelve planks in both cases. With the example pack and selector,
the server inventory must contain three red and four blue dye after five dirt
are consumed. The milk case must leave one empty bucket and two pink dye.

The standalone replay records the selector before opening, while the strip
is open, after clicking the result slot to dismiss it and after reopening.
The audit compares the revision, all 46 slots and the cursor. With Pillow
installed, also check the actual frames. The offline multiplayer warning
can cover the top 56 GUI pixels immediately after joining. This check uses
the button and the visible lower edges of both tiles. The integrated
scenarios below test the full strip without the warning.

```bash
python3 tools/pixels.py "$run"/selected/*/*/*/clients/Amber --scale 2 --dismissal
```

`transactions` checks an oak-only ingredient alongside an ingredient that
accepts any plank. Both the oak and birch stacks must remain in place until
the player takes the item. A second conflict uses milk and water buckets
and must return two buckets. Finally the server gives the player spare dirt
while the strip is open and again after selection. The first grant must
prevent placement. The second must prevent automatic re-selection.

`pressure` uses nine layers of a reflected pattern. Eight times in a row,
take a yellow result, verify that the server restored it and switch back
to white. The audit checks all 45 non-result slots and the cursor on each
switch. After the last craft the player must have sixteen yellow dye,
one white dye and no ingredients left.

### Dedicated-server diagnostics and isolation

```bash
polymorph_replay suite regression --mod "$out/test-pack"
polymorph_replay isolation isolation --mod "$out/server-only" \
  --client-mod "$out/unpacked" --server-expect-log "CHOICE_DATA ready" \
  --client "Cobalt=$run/cases/isolation-Cobalt.json"
polymorph_replay refusal refusal --mod "$out/refusal-pack"
polymorph_replay probe api-probe --mod tests/probe
polymorph_replay smithing smithing --mod "$out/smithing"
```

The regression suite combines five cases that can also be run separately.

| Name | Evidence |
| --- | --- |
| `basic` | Live server menu reads, alternate yields, stacked cursor pickups, quick-move, re-selection, milk remainder, reflection and plank tags. |
| `guards` | Exact input data and menu revisions, extra ingredients, unequal layers, full inventory, same item with different yields, book revocation and recovery. |
| `components` | Named armor keeps its custom data when dyed. A named result keeps the exact component payload, including the NBT byte type. |
| `shapes` | Duplicate outputs, a reflected shape with a hole, offhand counts before and after an ordinary close with and without a selection. |
| `other` | A single recipe, the 2×2 inventory, incompatible furnace output, unchanged fuel, normal smelting and saved recipe credit. |

Run `polymorph_replay capacity capacity --mod "$out/server-only" --client-mod "$out/unpacked"`
to test the 64-item boundary separately. A quick-move must fill the last
empty slot and then stop. After space is freed, the two selected crafts and
62 ordinary crafts must account for all ingredients.

`isolation` has two players using the same table from opposite sides. Only
one selects red. Both take their own result, reload data, close the table,
restart the dedicated server, reconnect and check inventory counts and
selection reset. `refusal` uses a deliberately empty tag in a separate
fixture. The expected server warning confirms it cannot place the recipe.
The before and after menu must be identical, and the default must still craft.

The diagnostic mod in [tests/probe](../tests/probe) uses J to request a
server-side read of the sender's live menu. K and L directly request recipe
displays for the [API reproducer](api-reproducer.md), bypassing selector
guards. Only the `probe` case uses those two keys. Do not distribute this
mod or add it to a regular game.

The separate `smithing` probe checks that a queued alternate display does
not change which sword the server awards. It repeats the request with a
custom name and a Sharpness enchantment, then checks both on the crafted
item. Its K key operates only on the synthetic smithing setup.

### Integrated client, graphics and normal server startup

```bash
python3 tests/client.py "$run/table.json" --gallery --book --guards --scale 3
polymorph_fleet --kind client --mod "$out/test-pack" --scenario "$run/table.json" \
  --out-dir "$run/table"
python3 tools/audit.py "$run/table"
python3 tools/pixels.py "$run"/table/*/*/* --scale 3

polymorph_fleet --kind server --mod "$out/unpacked" --server-cmd reload \
  --server-cmd "say PM_RELOADED" --stage1-expect-log PM_RELOADED --restart \
  --restart-cmd "say PM_RESTARTED" --restart-expect-log PM_RESTARTED \
  --forbid-log TRAP_ --forbid-log SVC_ERR_ --forbid-log QUARANTINE \
  --forbid-log CMD_EXEC_FAIL --cmd-delay 2 --out-dir "$run/restart"
python3 tools/audit.py "$run/restart"
```

The optional pixel audit needs Pillow and the single case directory
containing `open.png`. It reads lossless screenshots without altering them.
It checks the button, highlighted button, four tile frames, odd and even
row origins and the shifted book view. The mask excludes transparency, item
art, stack counts and areas that may be covered by the vanilla tooltip.

To replay the [gallery](../README.md#gallery), generate separate scenes
with `--gallery --book --software --scale 3` and
`--gallery --book --software --scale 2`. Use the same integrated-client
command with `--render software`. The 3× case supplies `timber.png`,
`warped.png` and `hover.png`. The 2× case fits all sixteen choices in
`overflow.png`. Each starts a fresh superflat world, builds the workshop,
unlocks recipes and switches to survival. The scenes keep Marrow's default
arena seed `120265299357559` and set clear weather at noon.
The fixture adds five plank choices to the regular oak planks recipe.
It also provides two dye recipes for dirt and sixteen concrete powder
recipes for sand. The playable layers alone contain none of these recipes.

Repeat with `--scale 2`, `--scale 4`, and `--narrow` in fresh directories.
The narrow case uses 320×240 logical pixels at 4× and must reach the last
choice by scrolling. The recipe book should hide the selector while it
covers the table. For the software renderer use `--render software` in
Fleet and `--software` when generating the client scenario. That setting
allows the Vulkan initialization warning when Minecraft falls back to
OpenGL. Authentication warnings from the offline test client are listed
explicitly. The scenarios require strict input and log checks.

Use `--modes --book --scale 3` for the adventure and creative control.
The client takes the selected result in adventure mode, then opens the
same table with the same inputs in creative mode. The ordinary result
must appear without the selector.

For viewer checks, copy one compatible viewer with its matching assets
into a fresh copy of `$out/test-pack`, then run `viewer` and the client
gallery without `--book`. Test each viewer separately. Do not include any
viewer in the published layers. Pass `--viewer emi` or `--viewer jei` to
the pixel audit for the corresponding tooltip position and height.
The server-only startup test verifies that a client mod in the pack
does not prevent a normal restart. Actual
crafting behavior is checked by the live player scenarios above.
