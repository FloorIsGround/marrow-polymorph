# Behavior reference

The reference was [Polymorph 1.1.0+1.21.1 for NeoForge](https://www.curseforge.com/minecraft/mc-mods/polymorph/files/6794589)
by Illusive Soulworks. Project 388800, file 6794589. SHA-256 of the reference
artifact was `bec8118978adeb052de9c4eaf9a595830621d82515a764f32f9c8a4dd52ab94b`.

In a private Minecraft 1.21.1 game, a separate fixture supplied overlapping
recipes. The observations below came from interacting with the game. No
original executable, implementation source, class files, capture or world
is distributed here. The six original interface sprites are unchanged. Their
digests and the three upstream license files are pinned in
[upstream.sha256](../tests/upstream.sha256).

## Crafting

Two different recipes with identical input produced either blue dye ×2
or red dye ×1. With both available a 16×16 button appeared above slot 0.
Clicking opened a row of square tiles. The active item had a green frame.
The other frames were gray. Hovering changed the background and showed
the item tooltip. Either mouse button selected a tile. Selecting the current
item, clicking outside or clicking the button again closed the strip.
Escape closed the menu. Consuming the last ingredient removed the button.

The ordering stayed stable on selection. A third recipe and a six-result
case established the odd and even row offsets. Equivalent item-and-count
outputs were combined. Two different counts of the same item were distinct.
The reference retained the choice on pickup, and shift-click could take a
whole stack of crafts without drawing spare items into the grid.
With three renamed dirt on the table and five plain dirt in the hotbar,
selecting red and taking one left two renamed dirt in the grid, five plain
dirt in the hotbar and red in the result slot. The Marrow version withholds
the selector here because vanilla recipe placement can move these inputs.

At 960×540, GUI scale 2, the following values were measured in GUI pixels.

| Element | Left | Top | Size |
| --- | ---: | ---: | --- |
| Result item | 276 | 87 | 16×16 |
| Selector | 276 | 65 | 16×16 |
| Two choices | 260 | 39 | 50×25 |
| Three choices | 247 | 39 | 75×25 |
| Six choices | 210 | 39 | 150×25 |
| Ten choices | 160 | 39 | 250×25 |

Each tile contains a 16×16 item inset four pixels from its top-left corner.
The six button and tile states matched 5,624 visible opaque pixels from the
original sprites at 2×, excluding the item, stack count and tooltip area.
The strip can extend past the menu panel. The reference exposed fifteen
tiles for 26 distinct outputs at this position and viewport. The visible
tiles stayed identical after scrolling over the middle tile, last tile
and button, and after Shift-scroll. Choosing the rightmost visible item
and reopening the strip showed the same fifteen choices. This adaptation
scrolls a truncated row. At a logical width of 320 pixels, the last of
sixteen choices was reached and selected.

## Other menus

The reference offered the 2×2 inventory grid and retained the selection
when using a table. A furnace also allowed alternatives. A conflicting
output already in the furnace blocked the newly selected output until
the old stack was removed. The choice survived a data reload and a
save, exit and world reopen. The furnace subsequently cooked the selected
item.

At a smithing table a paper template, diamond sword and gold ingot
matched two test transformations. Switching from gold to iron and
shift-clicking consumed all three ingredients and gave an iron sword.
The iron choice was still active after reopening the table with a renamed,
enchanted diamond sword. Switching back to gold and taking the sword
preserved its name and Sharpness I.

These observations describe the original. The Marrow port leaves these
menus untouched for the reasons in [the API reproducer](api-reproducer.md).

## Artwork and notices

The [release-era license](https://github.com/illusivesoulworks/polymorph/blob/d27009ce0d045f347a891d84cbda5f146a4ef4db/LICENSE)
and [asset grant](https://github.com/illusivesoulworks/polymorph/blob/d27009ce0d045f347a891d84cbda5f146a4ef4db/README.md#license)
accompany the original project's attribution in [NOTICE](../NOTICE).
The complete GPLv3 and LGPLv3 texts are in [COPYING](../COPYING) and
[COPYING.LESSER.txt](../COPYING.LESSER.txt).
