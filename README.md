# Polymorph for Marrow

Choose what to craft when two unlocked recipes use the same ingredients.
This is an unofficial, independent adaptation of
[Polymorph 1.1.0+1.21.1](https://www.curseforge.com/minecraft/mc-mods/polymorph/files/6794589)
by Illusive Soulworks.

**0.1.0 · Minecraft 26.4.1 · Marrow 0.3.26 · Client only**

![The crafting table shows six plank choices for the same oak log in a test data pack.](docs/media/timber.png)

<!-- release-gallery -->
[Download 0.1.1](https://github.com/FloorIsGround/marrow-polymorph/releases/tag/v0.1.1) · Client only · [Release checks](release/README.md)

<!-- /release-gallery -->

## Using the selector

1. Open a **crafting table** in survival or adventure mode. Place the same
   number of items in each occupied input slot.
2. If the small button appears above the result, click it. The green frame
   marks the item currently in the result slot. Hover over a tile for its
   item tooltip. Scroll over a long row to reach the remaining choices.
3. Click the item you want. Wait for the result slot to change, then take
   the item as usual. Clicking outside the row dismisses it.

Polymorph uses Marrow's `MenuWrite` permission to send a normal recipe-book
placement request for the selected recipe. The server validates the request
and decides what appears in the result slot. Selecting a recipe does not
craft anything. When you take the result, the server consumes the ingredients
and handles leftovers, such as the empty bucket from a milk bucket.

The server does not keep a persistent binding to your choice. After a
confirmed single craft, Polymorph can request the same recipe again.
**Shift-clicking an alternate recipe may craft just once per click.**
Wait for the result you want to reappear before clicking again.

## When the button stays hidden

Both recipes must appear in your unlocked recipe book and match this grid.
Use a free cursor, leave room in your inventory and put spare ingredients
away. That includes substitutes such as other kinds of planks. Vanilla
recipe placement can otherwise move extra items into the grid. Renamed,
enchanted, damaged or otherwise customized ingredients also hide the selector.

This version covers ordinary shaped and shapeless recipes at a **3×3 table**.
The player inventory, furnaces, smithing and custom machines keep their
normal controls. Dynamic recipes and component-specific outputs cannot be
fully described by the available recipe displays. Read the
[compatibility notes](docs/compatibility.md) before using a custom recipe pack.

## Gallery

These unedited gameplay captures use example conflicts from a disposable
test data pack. The playable mod adds no recipes, blocks or items.

![Warped planks are now selected. The input stack still contains eight logs.](docs/media/warped.png)

![Hovering over red dye shows its name while the current blue dye tile stays green.](docs/media/hover.png)

![Sixteen concrete powder colors share a sand input in the example data pack.](docs/media/overflow.png)

![The selector follows the result slot when you open the recipe book.](docs/media/book.png)

## Installing and building

Use the `polymorph` client mod with its matching asset layer. It needs no
server plugin or recipe viewer. Keep the test fixtures out of your game.
The editable project is in [mod](mod). With the matching Marrow SDK and
Blood 0.0.26 installed, follow the [build and test guide](docs/testing.md)
to compile from source, verify both layers and rebuild from those layers.
See the [verification record](docs/verification.md) for the live test results
and the [API reproducer](docs/api-reproducer.md) for the menu restrictions.

## Credits and license

Illusive Soulworks created Polymorph and the six original interface sprites
used here. FloorIsGround and contributors wrote this Blood implementation
independently. The [reference notes](docs/reference.md) describe the observed
behavior and link to the original license and artwork grant. This project is
unaffiliated with Illusive Soulworks, Mojang or Microsoft.

Licensed under **MIT AND LGPL-3.0-or-later** (clean-room Blood code under [MIT](LICENSE-MIT); six upstream GUI sprites under [LGPL-3.0-or-later](COPYING.LESSER.txt)). See [LICENSE](LICENSE), [NOTICE](NOTICE), [upstream notice](LICENSE-UPSTREAM), [GNU GPLv3](COPYING) and [GNU LGPLv3](COPYING.LESSER.txt).
