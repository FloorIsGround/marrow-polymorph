#!/usr/bin/env python3
"""Write a strict, disposable Marrow integrated-client scenario."""
import argparse
import json
from pathlib import Path


def scenario(scale=2, gallery=False, software=False, book=False, narrow=False, guards=False, modes=False):
    steps = []
    # Fleet uses a new game directory for each case. Override resolution
    # for 4× so it doesn't get clamped to 3× by the default 720p window.
    if narrow:
        scale = 4
    width, height = ((1280, 960) if narrow else (1920, 1080)) if scale == 4 else (1280, 720)
    gui_width = (width + scale - 1) // scale
    left = (gui_width - 176) // 2
    top = ((height + scale - 1) // scale - 166) // 2
    dx, dy = left - 152, top - 52
    result = {
        "id": "polymorph_modes" if modes else f"polymorph_{'gallery' if gallery else 'table'}_x{scale}",
        "version": 1, "mc_versions": ["26.4.1"], "timeout_ms": 240000,
        "viewport": [width, height],
        "strict_input": True, "strict_logs": True,
        "allow_log_patterns": [
            "Failed to fetch user properties", "Failed to fetch Realms feature flags",
            "MinecraftClientHttpException[type=HTTP_ERROR, status=401, response=ErrorResponse[path=/player/attributes",
            "MinecraftClientHttpException[type=HTTP_ERROR, status=401, response=null]"
        ],
        "options": {"tutorialStep": "none", "guiScale": str(scale),
                    "overrideWidth": str(width), "overrideHeight": str(height)},
        "world": {"name": "workbench", "preset": "superflat", "mode": "creative",
                  "cheats": True, "time": "noon", "weather": "clear"},
        "assertions": [
            {"type": "ring_counters", "dropped_commands": 0},
            {"type": "logs_absent", "patterns": ["TRAP_", "CMD_EXEC_FAIL", "SVC_ERR_", "QUARANTINE",
                                                  "Missing texture", "Unable to load model"]},
        ],
        "steps": steps
    }

    if software:
        # In the isolated software renderer, Minecraft rejects lavapipe and
        # selects its working OpenGL backend. Keep other renderer faults fatal.
        result["allow_log_patterns"].append("Failed to create backend Vulkan")

    def add(kind, **args):
        steps.append({"type": kind, **args})

    def cmd(text):
        add("cmd", text="/" + text)

    def check(field, value):
        add("wait_state", field="client." + field, value=value,
            timeout_ms=8000, poll_ms=45)

    def act(kind, **args):
        steps.append({"method": "POST", "path": "/act", "body": {"type": kind, **args}})
        check("synth_queue_len", 0)
        add("wait", ticks=4)

    def move(x=235, y=38):
        act("mouse_move", space="gui", x=x + dx, y=y + dy)

    def click(x, y, button=0):
        move(x, y)
        act("click", space="gui", x=x + dx, y=y + dy, button=button, action="tap", hold_ticks=2)

    def shot(name):
        add("screenshot", save=name + ".png", non_blank=True)

    def slot(n, item, count):
        check(f"menu.slots.{n}.item", "minecraft:" + item)
        check(f"menu.slots.{n}.count", count)

    def table(cell=(190, 77)):
        cmd("tp @p 0.5 64 0.5 0 20")
        add("wait", ticks=10)
        act("look", at=[0.5, 64.5, 3.5])
        act("click", space="gui", x=240 + dx, y=135 + dy, button=1, action="tap", hold_ticks=2)
        add("wait", ticks=10)
        check("menu.slot_count", 46)
        check("menu.left_pos", left)
        check("menu.top_pos", top)
        click(168, 202)
        click(*cell)

    def close():
        act("key", key="Escape", action="tap", hold_ticks=2)
        add("wait", ticks=6)
        add("tree_absent", owner_mod="polymorph")

    def open_dirt():
        cmd("item replace entity @p hotbar.0 with dirt 4")
        if gallery:
            for position, item in [(2, "iron_pickaxe"), (3, "iron_axe"), (5, "bread 6"), (6, "torch 24")]:
                cmd(f"item replace entity @p hotbar.{position} with {item}")
        act("select_hotbar", slot=8)
        add("wait", ticks=25)
        table()
        slot(0, "blue_dye", 2)
        slot(1, "dirt", 4)
        move()

    cmd("difficulty peaceful")
    cmd("fill -10 63 -10 10 63 10 spruce_planks")
    cmd("tp @p 0.5 64 0.5 0 20")
    cmd("setblock 0 64 3 crafting_table")
    if gallery:
        workshop(cmd)
    cmd("gamemode adventure @p" if modes else "gamemode survival @p")
    cmd("recipe give @p *")
    open_dirt()
    add("tree_has", id="mod:polymorph/polymorph.selector", nonzero_bounds=True)
    # Let the vanilla unlock notification clear before measuring the UI.
    add("wait", ticks=260, timeout_ms=30000)
    shot("closed")
    move(284, 73)
    shot("button")
    click(284, 73)
    move()
    add("tree_has", id="mod:polymorph/polymorph.outputs", nonzero_bounds=True)
    shot("open")
    move(271, 51)
    add("wait", ticks=9)
    shot("current")
    move(297, 51)
    add("wait", ticks=9)
    shot("hover")
    click(297, 51)
    slot(0, "red_dye", 1)
    slot(1, "dirt", 4)
    check("menu.carried.count", 0)
    move()
    shot("changed")
    click(284, 95)
    check("menu.carried.id", "minecraft:red_dye")
    check("menu.carried.count", 1)
    slot(0, "red_dye", 1)
    click(186, 202)
    slot(38, "red_dye", 1)
    slot(1, "dirt", 3)
    if book:
        click(167, 95)
        add("wait", ticks=8)
        if narrow:
            add("tree_absent", owner_mod="polymorph")
            shot("narrow")
            act("key", key="Escape", action="tap", hold_ticks=2)
        else:
            check("menu.left_pos", left + 77)
            add("tree_has", id="mod:polymorph/polymorph.selector", nonzero_bounds=True)
            click(284 + 77, 73)
            move(225 + 77, 50)
            add("tree_has", id="mod:polymorph/polymorph.outputs", nonzero_bounds=True)
            shot("book")
            click(271 + 77, 51)
            slot(0, "blue_dye", 2)
            slot(1, "dirt", 3)
            click(167 + 77, 95)
        check("menu.left_pos", left)
        add("tree_has", id="mod:polymorph/polymorph.selector", nonzero_bounds=True)
    close()
    add("item_total_eq", item="minecraft:red_dye", expected=1)
    add("item_total_eq", item="minecraft:dirt", expected=3)
    add("item_total_eq", item="minecraft:blue_dye", expected=0)
    if gallery:
        cmd("item replace entity @p hotbar.0 with oak_log 8")
        cmd("item replace entity @p hotbar.1 with oak_sapling 3")
        cmd("item replace entity @p inventory.8 with apple 3")
        cmd("item replace entity @p inventory.7 with iron_ingot 12")
        table((208, 95))
        slot(5, "oak_log", 8)
        click(284, 73)
        move()
        add("wait", ticks=95, timeout_ms=15000)
        shot("timber")
        click(347, 51)
        slot(0, "warped_planks", 4)
        slot(5, "oak_log", 8)
        click(284, 73)
        move()
        shot("warped")
        click(284, 73)
        click(284, 95)
        check("menu.carried.id", "minecraft:warped_planks")
        check("menu.carried.count", 4)
        slot(5, "oak_log", 7)
        slot(0, "warped_planks", 4)
        click(240, 202)
        close()
        add("item_total_eq", item="minecraft:warped_planks", expected=4)
        cmd("item replace entity @p hotbar.0 with oak_planks 3")
        cmd("item replace entity @p hotbar.1 with feather 3")
        table((208, 95))
        click(186, 202)
        click(226, 95)
        slot(0, "brown_dye", 1)
        # Warped planks are also in the planks tag. They must block this
        # chooser until removed, even though the grid contains oak planks.
        slot(41, "warped_planks", 4)
        add("tree_absent", owner_mod="polymorph")
        cmd("item replace entity @p hotbar.4 with shears")
        slot(41, "shears", 1)
        add("wait", ticks=5)
        click(284, 73)
        move()
        shot("three")
        click(284, 51)
        slot(0, "magenta_dye", 1)
        click(284, 73)
        move(284, 51)
        shot("magenta")
        close()
        cmd("clear @p")
        cmd("item replace entity @p hotbar.0 with sand")
        table()
        click(284, 73)
        move()
        shot("overflow")
        visible = min(16, 2 * (gui_width - (285 + dx)) // 25)
        origin = 285 - (25 * visible + 1) // 2
        last = origin + 25 * (visible - 1) + 12
        for _ in range(16 - visible):
            move(last, 51)
            act("scroll", dx=0, dy=-1)
        click(last, 51)
        slot(0, "yellow_concrete_powder", 1)
        close()
    if guards:
        for expression, item, amount, output, count in [
            ("birch_log 2", "birch_log", 2, "birch_planks", 4),
            ('dirt[minecraft:custom_name="Kept"] 3', "dirt", 3, "blue_dye", 2),
            ("dirt[minecraft:custom_data={keep:73}] 3", "dirt", 3, "blue_dye", 2),
            ("bow[minecraft:damage=25]", "bow", 1, "black_dye", 1),
            ("bow[minecraft:enchantments={power:1}]", "bow", 1, "black_dye", 1),
            ("flint 2", "flint", 2, "gray_dye", 1),
            ("brick 2", "brick", 2, "apple", 1),
        ]:
            cmd("clear @p")
            cmd("item replace entity @p hotbar.0 with " + expression)
            table()
            slot(1, item, amount)
            slot(0, output, count)
            add("tree_absent", owner_mod="polymorph")
            click(284, 73)
            add("tree_absent", owner_mod="polymorph")
            slot(1, item, amount)
            slot(0, output, count)
            check("menu.carried.count", 0)
            close()
            add("item_total_eq", item="minecraft:" + item, expected=amount)
            add("item_total_eq", item="minecraft:" + output, expected=0)

        cmd("clear @p")
        cmd("item replace entity @p hotbar.0 with dirt 3")
        table()
        click(284, 73)
        add("tree_has", id="mod:polymorph/polymorph.outputs", nonzero_bounds=True)
        cmd("item replace entity @p hotbar.1 with dirt 5")
        slot(38, "dirt", 5)
        add("wait", ticks=5)
        add("tree_absent", owner_mod="polymorph")
        slot(0, "blue_dye", 2)
        slot(1, "dirt", 3)
        close()
        add("item_total_eq", item="minecraft:dirt", expected=8)

        cmd("clear @p")
        cmd("item replace entity @p hotbar.0 with dirt 3")
        table()
        click(284, 73)
        cmd("recipe take @p choiceproof:dirt_red")
        add("wait", ticks=12)
        add("tree_absent", owner_mod="polymorph")
        slot(1, "dirt", 3)
        slot(0, "blue_dye", 2)
        cmd("recipe give @p choiceproof:dirt_red")
        add("wait", ticks=12)
        add("tree_has", id="mod:polymorph/polymorph.selector", nonzero_bounds=True)
        close()
        add("item_total_eq", item="minecraft:dirt", expected=3)

        # The same conflict in the player's 2×2 menu must stay vanilla.
        act("key", key="e", action="tap", hold_ticks=2)
        check("menu.container_id", 0)
        click(168, 202)
        click(258, 78)
        slot(1, "dirt", 3)
        slot(0, "blue_dye", 2)
        add("tree_absent", owner_mod="polymorph")
        close()
        add("item_total_eq", item="minecraft:dirt", expected=3)

        cmd("clear @p")
        cmd("item replace entity @p hotbar.0 with gravel 2")
        cmd("setblock 0 64 3 furnace[facing=north]")
        add("wait", ticks=10)
        act("look", at=[0.5, 64.5, 3.5])
        act("click", space="gui", x=240 + dx, y=135 + dy, button=1, action="tap", hold_ticks=2)
        check("menu.slot_count", 39)
        click(168, 202)
        click(216, 77)
        slot(0, "gravel", 2)
        add("tree_absent", owner_mod="polymorph")
        close()
    if modes:
        cmd("clear @p")
        if guards:
            cmd("setblock 0 64 3 crafting_table")
        cmd("gamemode creative @p")
        add("wait", ticks=12)
        open_dirt()
        add("wait", ticks=15)
        add("tree_absent", owner_mod="polymorph")
        shot("creative")
    return result


def workshop(cmd):
    """Build a daylit workbench in a new superflat world."""
    cmd("fill -5 64 5 5 68 5 stripped_oak_log")
    cmd("fill -5 65 5 5 67 5 glass_pane")
    for x in (-5, -2, 2, 5):
        cmd(f"fill {x} 64 5 {x} 68 5 spruce_log")
    cmd("fill -5 64 3 -2 64 3 barrel[facing=north]")
    cmd("fill 2 64 3 5 64 3 bookshelf")
    for x in (-2, 2):
        cmd(f"setblock {x} 65 3 lantern")
    for x, block in [(-3, "potted_red_tulip"), (3, "potted_fern")]:
        cmd(f"setblock {x} 65 3 {block}")
    cmd("fill -4 63 -4 4 63 2 oak_planks")
    cmd("fill -5 63 -4 -5 68 4 spruce_planks")
    cmd("fill 5 63 -4 5 68 4 spruce_planks")
    cmd("fill -5 69 -4 5 69 5 spruce_slab")
    cmd("fill -10 63 6 10 63 10 grass_block")
    cmd("fill -10 64 8 10 65 8 oak_leaves[persistent=true]")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--scale", default=2, choices=[2, 3, 4], type=int)
    parser.add_argument("--narrow", action="store_true", help="320×240 logical viewport at GUI scale 4")
    parser.add_argument("--book", action="store_true", help="Exercise the built-in recipe book")
    parser.add_argument("--gallery", action="store_true")
    parser.add_argument("--guards", action="store_true", help="Verify the selector is absent on unsafe inputs")
    parser.add_argument("--modes", action="store_true", help="Check adventure selection and creative exclusion")
    parser.add_argument("--software", action="store_true", help="Allow the known Vulkan-to-OpenGL fallback")
    a = parser.parse_args()
    data = scenario(a.scale, a.gallery, a.software, a.book, a.narrow, a.guards, a.modes)
    a.path.write_text(json.dumps(data, indent=2) + "\n")
