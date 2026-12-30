# Verification for 0.1.0

Tested on December 30, 2026 with Minecraft 26.4.1, Marrow 0.3.26 and
Blood 0.0.26. The result is a client-side selector for **crafting tables**.
The [compatibility notes](compatibility.md) explain which inputs it accepts.
See [Build and test](testing.md) to repeat these checks.

## Dedicated servers

These runs used disposable survival worlds. The counts include actions
and waits as well as assertions. The server checks count the expected
inventory, block and menu observations in the server log.

| Scenario | Steps passed | Server checks | Observed result |
| --- | ---: | ---: | --- |
| Conflict control, no client mods | 47/47 | 2 | Three dirt gave six blue dye through pickup and quick-move. |
| Selector as the sole client mod | 264/264 | 9 | Reopening after outside dismissal kept all inputs. Five dirt gave three red and four blue dye. The alternate milk recipe returned its bucket. |
| Transactions | 183/183 | 12 | Overlapping plank ingredients stayed in their slots. Two filled buckets returned two empty buckets. Late spares prevented placement and repeat requests. |
| Repeated switches | 346/346 | 4 | Eight alternate crafts and one default craft gave sixteen yellow and one white dye. Each switch changed only the result. |
| Capacity | 109/109 | 3 | A full inventory stopped further crafting. All 64 inputs accounted for two red and 124 blue dye. |
| Two players, one table | 211/211 | 16 | Separate choices and inventories, data reload, clean server restart, both clients reconnected. Items persisted and the table reopened with the default recipe. |
| Regression suite with a menu probe | 1,017/1,017 | 60 | Component data, spare stacks, recipe revocation, duplicate outputs, shaped holes, offhand items, inventory grid and furnace behavior. |
| Unplaceable recipe | 67/67 | 2 | The server ignored a display with an empty tag. Every slot, cursor and menu revision stayed unchanged. The default still crafted. |
| Unmodified server, no client mods | 46/46 | 2 | Three oak logs gave twelve planks. |
| Unmodified server, selector installed | 46/46 | 2 | Same pickup, shift-click and final counts. |

In one earlier run a click immediately after quick-move failed to switch
from yellow to white. The script checked for yellow before confirming the
transfer, so the pre-click result could satisfy that check. The current
replay waits for both inputs to decrease, the inventory to receive the
yield and the selector to render. A separate server trace then showed
yellow ×2 at revision 8 and white ×1 at revision 9 with both inputs intact.
No automatic retry was added. Wait for the button to return before switching.

In a separate replay at about 1.5 frames per second, a fixed delay between
pressing the selector and clicking the result was shorter than a single
frame. That second click performed a normal craft. The replay had no
evidence that the strip was open. The standalone test now captures the
button, open strip, dismissal and reopening separately. It checks that
clicking the result while the strip is shown leaves the cursor, all slots
and the menu revision unchanged.

The regular selector uses only the vanilla recipe-book placement request.
The separate [diagnostic cases](api-reproducer.md) bypass it to test the
host API. The raw placement case passed 194 steps and the smithing case
passed 121. These tests confirm why the selector stays off in the 2×2
grid, smithing table and furnace. The furnace credited both smelts to the
default recipe. The smithing table returned the default sword, preserving
its custom name and enchantment.

## Rendering and packaging

* All 18 Blood tests passed with the default runner, native release,
  AddressSanitizer and UndefinedBehaviorSanitizer. Marrow passed the same
  18 tests. In VM-only mode the seven pure tests passed. The eleven host
  tests require native execution. Lint, strict wiring, texture references
  and sandbox checks passed.
* Both editable layers were extracted and compiled together. Inspection
  found one client mod and no content definitions. Each included file
  matched its source. The six original sprites and three upstream notices
  also matched the pinned digests.
* Integrated clients passed 396, 414 and 402 steps at GUI scales 2, 3 and
  4 respectively. All six sprite states matched the opaque pixels sampled
  in the gameplay captures. The checks compared 40,996, 85,167 and 159,792
  pixels respectively, excluding item art, transparency and tooltip masks.
* The expanded scenarios passed 918 steps each at 1280×720 and 1280×960.
  The narrow view reached the sixteenth choice by scrolling. The selector
  was absent under the narrow recipe book and on unsupported menus.
* Adventure and creative mode passed 196 steps. The client took the
  selected result in adventure mode. The button was absent in creative.
* EMI 0.0.2 and JEI 0.0.6 each passed 376 integrated-client steps and 109
  multiplayer steps in separate packs. Neither viewer ships with this mod.
* Dedicated startup, data reload and clean restart passed on three test
  hosts. Live gameplay checks ran on Linux and Windows.

The original behavior was checked separately in a private 1.21.1 game.
The [reference notes](reference.md) distinguish those observations from
the features available on Marrow.
