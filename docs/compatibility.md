# Which recipes can I choose?

This build uses the survival and adventure crafting table on Minecraft 26.4.1.
Put the same number of items in each occupied grid slot. The button appears
above the result when the server has sent at least two different matching
outputs to your recipe book. The green frame follows the actual result slot.
Open the strip with a left click, then left- or right-click the item you want.
A second click on the button or an outside click closes the strip. Take the
result normally.

The strip follows the result when the recipe book moves the table to one
side. With a long list, scroll over the strip to reach more options. There
is no page counter. Slots under the open strip do not receive the press or
release.

## Why the button sometimes disappears

The recipe book doubles as an ingredient-placement tool. A normal request
can move items. The selector checks the live menu both when drawing and when
you click. Leave some free inventory space and put spare ingredients away,
including other planks or other members of an ingredient tag. Use an empty
cursor. Named, damaged, enchanted or otherwise component-patched inputs
and patched current results are excluded. The plain item identity and count
alone do not tell whether two stacks can be combined.

The display must describe a shaped or shapeless recipe for this exact grid.
Shaped patterns can be translated or horizontally reflected. Empty spaces
must stay empty. Shapeless ingredients must have a one-to-one assignment to
the occupied cells, including when two tags overlap. Duplicate outputs with
the same item and count share one tile. Different counts of the same item
are available with one ingredient layer only. Minecraft's quick-move loop can
otherwise continue through a different recipe that produces the same item.

An ingredient with more than 256 alternatives is skipped. The chooser
also stops at 256 distinct outputs, 512 matching displays or 8,192 distinct
ingredient items. The chooser stays hidden if the menu
layout, recipe book, current output or item identifiers cannot be established.
Creative players, virtual screens, drag crafting, focused input boxes,
overlay opt-outs and the narrow book view are also excluded.

## Server decisions

The only menu operation is a vanilla recipe-book placement request. It carries
the current container ID, an unlocked recipe display ID and `use_max_items=false`.
The server performs recipe matching, creates the result, accounts for the
ingredients, applies remainders and handles ordinary clicks. The mod has no
custom network channel, item writes, client-side output replacement, command
execution or simulated result clicks.

A request being queued does not mean the server accepted it. The selector
waits for the menu revision and actual result to change. If the server refuses
or the menu no longer matches, the mod does not take an item or try another
recipe. Wait for the visible result before crafting.

There are two limits to what a recipe display can tell the client.

* A result can have a custom name or other components absent from its
  preview. If the server returns such a result, the selector goes away.
  The actual item keeps its components. There is no automatic re-selection.
* A server can advertise an unplaceable shaped recipe. An empty ingredient
  tag resolves to the same zero-length list as a deliberately blank square.
  Its tile can appear. In the refusal test the server ignored the request,
  the grid and cursor stayed intact and normal crafting remained available
  after a two-second timeout.

After a confirmed selection, the mod can request it again when a normal
result click used exactly one layer. It checks each input, the menu revision,
the identity and count of the output on the cursor or in the inventory and
the newly returned result. A predicted empty result is insufficient. The
selection expires with the table, world or recipe-book snapshot. It is never
saved as an item or a persistent preference. A shift-click on an alternate
result can take just one recipe yield before vanilla returns to the default.
Use another shift-click after the result returns. A default recipe can still
consume the remaining layers in one vanilla shift-click.

## Where this differs from the original

| Surface | Marrow 0.3.26 behavior |
| --- | --- |
| Crafting table | Book-visible shaped and shapeless item recipes, subject to the safeguards above. |
| Player inventory 2×2 | No selector. The same placement request left the default recipe active. |
| Furnace, blast furnace and smoker | No selector. Choosing a display is not a binding on a cooking block entity. |
| Smithing | No selector. The server kept the default transform after a request for the alternate display. |
| Custom machines and other menus | No selector. Their inventory and recipe contracts are outside the table checks. |
| Dynamic recipes and component-sensitive results | Unsupported. Recipe displays expose item hashes and counts, without a complete server recipe, output patch or remainder contract. |
| Other recipe viewers | Tested separately with EMI 0.0.2 and JEI 0.0.6 on Marrow. The selector uses the standard HUD exclusion rectangles. Neither viewer is required. |

A server may change the recipe list, grant inventory items or replace the
menu after the client sends a request. Vanilla placement has no atomic
expected-grid or revision argument. The mod checks for changes before sending
and after receiving the result. It cannot make a remote server conditional
on a client snapshot. Use conventional, accurate recipe displays. A server
advertising inaccurate or partial ingredient sets can make vanilla placement
behave differently. The mod never attempts to undo a server inventory change.

See [the API reproducer](api-reproducer.md) for measured examples and the
operation a broader implementation would need.
