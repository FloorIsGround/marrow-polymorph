# Reproducing the menu limitation

Use a fresh disposable game. The fixture in [tests/probe](../tests/probe)
adds conflicting recipes and three diagnostic keys. It is excluded from the
playable distribution. **K and L deliberately bypass the selector's guards.**
Never install the probe in a game with valued items.

Run the `probe` scenario from [the test guide](testing.md) with the fixture
alone. The client receives recipe knowledge through the regular server
recipe book. J sends a single-byte read request to the fixture. The server
uses the authenticated sender to read their open menu. K or L requests an
unlocked display through `MenuWrite.menu_place_recipe`. There is no command
or packet that sets an output stack. Use the separate `basic` and `guards`
scenarios to exercise the real selector.

The separate [smithing fixture](../tests/smithing) uses two transformations
of a diamond sword with a paper template and a gold ingot. K checks all
three items, counts both matching displays and requests the iron sword.
The test compares the menu, takes the actual result and checks the server
inventory, including the custom name and enchantment on the second run.

## Fixed observations on 0.3.26

| Test | Observed server behavior |
| --- | --- |
| Three plain dirt in the 3×3 grid, no spares | The blue dye ×2 result changes to red dye ×1. The grid is unchanged. A manual quick-move gives one red and consumes one dirt. |
| Red selected, repeated ingredients | A manual quick-move consumes one layer. Vanilla recomputes the default blue recipe. |
| Same grid with five additional dirt in the inventory | Requesting red changes three dirt in the grid to four, leaving four in the inventory. |
| Named dirt, damaged bow or enchanted bow | The placement request returns the stack to the inventory and clears the grid. Its component data survives. |
| Milk bucket, pink result selected | Quick-move yields two pink dye and leaves the empty bucket. |
| Player inventory 2×2, same dirt inputs | The placement request does not change the blue result to red. |
| Two gravel, two smelting displays, lime requested, then add coal | The furnace makes two green dye, and the saved `RecipesUsed` credits `choiceproof:gravel_green` twice. |
| Smithing table with two transforms for the same three items | The client saw both displays and queued the iron sword. The result and menu revision stayed unchanged. Taking the item gave a golden sword in both the plain and enchanted cases. |
| Two shaped displays, one with a hole, one with an empty required tag | The second preview looks placeable to the client. The server ignores it. In the `refusal` case the menu revision, every slot and the cursor remain unchanged. |

The server-side `WorldRead.match_crafting` query still reported blue when
the actual table result slot contained red. Similarly, `match_cooking`
returned one match and a cooking time, with no way to activate the other
recipe. `Ui.menu_selectable_recipes` describes the stonecutter list.
`WorldWrite.player_menu_move` and `player_menu_permute` cannot select a
result recipe. The custom crafting callback handles a mod's own recipes.
A global reload filter cannot make independent choices for two users.

`Ui.recipe_ingredient` returns a list of matching item hashes. It has no
separate status for an empty shaped cell versus an unresolved tag. In the
`shapes` scenario the same reflected pattern with a real empty cell *does*
switch to red sandstone and produces it on quick-move. The `refusal` case
replaces just that cell in the alternate recipe with a required empty tag.
No recipe or item data from this test enters the selector package.

## Minimal additional host support

An implementation with broader parity needs an authenticated server operation
for an existing table, player crafting menu or cooking block. It must list
the matching recipes with stable IDs and assembled output components and
select one only if the recipe revision and actual input stacks still match.
It should leave inputs untouched when a request is stale or incompatible.
Vanilla's take and quick-move operations must use that same recipe for every
yield, including its real remainder calculation and recipe credit.

Cooking also needs a selected recipe on the block entity that survives save,
load and reload when still valid. It must coordinate input changes, a full
or incompatible output stack, progress, fuel and experience credit. Changing
the displayed icon or replacing an inventory slot cannot provide that
contract.
