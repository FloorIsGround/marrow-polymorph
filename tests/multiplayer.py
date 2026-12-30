#!/usr/bin/env python3
"""Generate dedicated-server replays for disposable, isolated Marrow Fleet worlds."""
import argparse
import json
from pathlib import Path


class Scenario:
    def __init__(self, name, player="Amber", x=0):
        self.name, self.player, self.x = name, player, x
        self.steps = []

    def add(self, kind, **args):
        self.steps.append(dict(type=kind, **args))

    def wait(self, ms=320):
        self.add("wait", ms=ms)

    def server(self, text, delay=220):
        self.add("server_cmd", text=text, wait_ms=delay)

    def server_check(self, condition, label):
        key = f"PM_OK_{self.player}_{label}"
        self.add("server_cmd", text=f"execute {condition} run say {key}",
                 wait_ms=180, expect_log="[Server] " + key, timeout_ms=12000)

    def inventory(self, index, item, count, label):
        test = f'Inventory[{{Slot:{index}b,id:"minecraft:{item}",count:{count}}}]'
        self.server_check(f"if data entity {self.player} {test}", label)

    def absent(self, item, label):
        self.server_check(f'unless data entity {self.player} Inventory[{{id:"minecraft:{item}"}}]', label)

    def setup(self, unlock=True):
        self.server("difficulty peaceful")
        x = self.x
        p = self.player
        self.server(f"tp {p} {x + .5} 65 0.5 0 20", 550)
        self.server(f"fill {x-3} 63 -3 {x+3} 63 6 stone")
        self.server(f"fill {x-3} 64 -3 {x+3} 68 6 air")
        self.server(f"tp {p} {x + .5} 64 0.5 0 20")
        self.server(f"gamemode survival {p}")
        self.server(f"setblock {x} 64 3 crafting_table")
        self.clear()
        if unlock:
            self.server(f"recipe give {p} *", 1000)

    def clear(self):
        self.server(f"clear {self.player}")

    def give(self, slot, item, count=1):
        self.server(f"item replace entity {self.player} hotbar.{slot} with minecraft:{item} {count}")

    def check(self, prop, value):
        self.add("assert_state", path="client.menu." + prop, equals=value, timeout_ms=8000)

    def slot(self, n, item, count):
        self.check(f"slots.{n}.item", "minecraft:" + item)
        self.check(f"slots.{n}.count", count)

    def empty(self, n):
        self.check(f"slots.{n}.count", 0)

    def cursor(self, count=0, item=None):
        self.check("carried.count", count)
        if item:
            self.check("carried.id", "minecraft:" + item)

    def key(self, key, action="tap"):
        self.add("key", key=key, action=action)
        self.wait(270)

    def click(self, slot, button="left"):
        self.add("click_menu_slot", slot=slot, button=button)
        self.wait(300)

    def place(self, cell=1, source=37):
        self.click(source)
        self.click(cell)
        self.cursor()

    def press(self, x=284, y=73, button="left"):
        self.add("click", space="gui", x=x, y=y, button=button)
        self.wait(380)

    def move(self, x=225, y=50):
        self.add("mouse_move", space="gui", x=x, y=y)
        self.wait()

    def choose(self, i, n=2, button="left"):
        self.press()
        self.press(285 - (n * 25 + 1) // 2 + 12 + 25 * i, 51, button)

    def quick(self):
        self.key("left_shift", "down")
        self.click(0)
        self.key("left_shift", "up")

    def open(self, size=46):
        self.add("click", button="right", x=480, y=270)
        self.wait(650)
        self.check("slot_count", size)

    def close(self):
        self.key("escape")
        self.wait(200)

    def state(self, name):
        self.add("state", save_as=name + ".json")

    def shot(self, name):
        self.add("screenshot", file=name + ".png")

    def witness(self, name, result):
        # J only asks the fixture to read this authenticated player's live
        # server menu. It never sends or accepts a stack or a player ID.
        if self.name == "standalone":
            self.state(name)
            return
        self.key("j")
        self.wait(280)
        self.add("logs_contains", target="server", pattern="CHOICE_PROOF " + result)
        self.state(name)

    def dismissal_frame(self, name):
        # A menu snapshot can arrive before its first rendered frame.
        # Record what a player can actually see before clicking slot 0.
        if self.name == "standalone":
            self.move()
            self.add("assert_state", path="client.synth_queue_len", equals=0, timeout_ms=8000)
            self.add("wait", frames=3, timeout_ms=15000)
            self.state(name)
            self.shot(name)

    def barrier(self, name):
        self.add("barrier", name=name, timeout_ms=100000)

    def write(self, dest):
        data = dict(name=self.name + "-" + self.player, steps=self.steps)
        (dest / f"{self.name}-{self.player}.json").write_text(json.dumps(data, indent=2) + "\n")


def control(s, vanilla=False):
    s.setup(unlock=not vanilla)
    item, output, n = ("oak_log", "oak_planks", 4) if vanilla else ("dirt", "blue_dye", 2)
    s.give(0, item, 3)
    s.open()
    s.place()
    s.slot(0, output, n)
    s.slot(1, item, 3)
    s.state("untouched")
    s.click(0)
    s.cursor(n, output)
    s.click(38)
    s.slot(38, output, n)
    s.slot(1, item, 2)
    s.quick()
    s.empty(0)
    s.empty(1)
    s.cursor()
    s.close()
    s.absent(item, "CONTROL_USED_INPUTS")
    # Vanilla quick-move combines the last two crafts into the existing stack.
    s.inventory(1, output, 3 * n, "CONTROL_YIELD")


def basic(s, viewer=False):
    s.setup()
    s.give(0, "dirt", 5)
    s.open()
    s.place()
    s.slot(0, "blue_dye", 2)
    s.witness("before", "grid=3 input=dirt x5 slot=0 meta=0 output=blue x2 match=blue")
    s.dismissal_frame("selector_ready")
    s.press()
    s.dismissal_frame("dismiss_open")
    s.click(0)  # outside the strip, but on a real slot
    s.dismissal_frame("dismissed")
    s.slot(1, "dirt", 5)
    s.cursor()
    s.press()
    s.move()
    s.shot("open")
    s.press(297, 51)
    s.slot(0, "red_dye", 1)
    s.slot(1, "dirt", 5)
    s.cursor()
    s.witness("red", "grid=3 input=dirt x5 slot=0 meta=0 output=red x1 match=blue")
    s.click(0)
    s.cursor(1, "red_dye")
    s.slot(1, "dirt", 4)
    s.slot(0, "red_dye", 1)
    s.click(0)
    s.cursor(2, "red_dye")
    s.slot(1, "dirt", 3)
    s.slot(0, "red_dye", 1)
    s.click(38)
    s.slot(38, "red_dye", 2)
    s.quick()
    s.slot(0, "red_dye", 1)
    s.slot(1, "dirt", 2)
    s.slot(38, "red_dye", 3)
    s.witness("reselected", "grid=3 input=dirt x2 slot=0 meta=0 output=red x1 match=blue")
    s.choose(0, button="right")
    s.slot(0, "blue_dye", 2)
    s.quick()
    s.empty(1)
    s.empty(0)
    s.slot(45, "blue_dye", 4)
    s.cursor()
    s.close()
    s.inventory(1, "red_dye", 3, "THREE_RED")
    s.inventory(8, "blue_dye", 4, "FOUR_BLUE")
    s.absent("dirt", "NO_SPARE")
    if viewer:
        return

    # A crafting remainder must come from the real result slot.
    s.clear()
    s.give(0, "milk_bucket")
    s.open()
    s.place()
    s.slot(0, "cyan_dye", 1)
    s.choose(1)
    s.slot(0, "pink_dye", 2)
    s.witness("selected_milk", "grid=3 input=milk x1 slot=0 meta=0 output=pink x2 match=cyan rem=bucket")
    s.quick()
    s.slot(1, "bucket", 1)
    s.slot(45, "pink_dye", 2)
    s.empty(0)
    s.close()
    s.inventory(0, "bucket", 1, "REMAINDER")
    s.inventory(8, "pink_dye", 2, "YIELD")
    s.absent("milk_bucket", "MILK_USED")

    # Same two ingredients, mirrored shaped and shapeless displays.
    s.clear()
    s.give(0, "clay_ball", 2)
    s.give(1, "dirt", 2)
    s.open()
    s.place(5)
    s.place(6, 38)
    s.slot(0, "white_dye", 1)
    s.choose(1)
    s.slot(0, "yellow_dye", 2)
    s.slot(5, "clay_ball", 2)
    s.slot(6, "dirt", 2)
    s.quick()
    # Slot zero also contained yellow before quick-move. Confirm the
    # transfer first, then wait for the returned result and drawn button.
    s.slot(5, "clay_ball", 1)
    s.slot(6, "dirt", 1)
    s.slot(45, "yellow_dye", 2)
    s.slot(0, "yellow_dye", 2)
    s.add("wait", frames=3)
    s.choose(0)
    s.slot(0, "white_dye", 1)
    s.quick()
    s.empty(0)
    s.empty(5)
    s.empty(6)
    s.close()
    s.inventory(8, "yellow_dye", 2, "MIRROR_YELLOW")
    s.inventory(7, "white_dye", 1, "MIRROR_WHITE")

    # One ingredient accepts any plank. No extra tag member is present.
    s.clear()
    s.give(0, "oak_planks", 2)
    s.give(1, "feather", 2)
    s.open()
    s.place(6)
    s.place(5, 38)
    s.slot(0, "brown_dye", 1)
    s.choose(1, 3)
    s.slot(0, "magenta_dye", 1)
    s.slot(6, "oak_planks", 2)
    s.slot(5, "feather", 2)
    s.choose(2, 3)
    s.slot(0, "purple_dye", 1)
    s.quick()
    s.slot(0, "purple_dye", 1)
    s.slot(6, "oak_planks", 1)
    s.slot(5, "feather", 1)
    s.close()
    s.inventory(8, "purple_dye", 1, "TAG_RESULT")


def guards(s):
    s.setup()
    # These clicks must never route to a recipe. They are in empty space on
    # an ordinary vanilla panel. Every case starts with an empty cursor.
    for label, stack, name, amount, output, n in [
        ("named", 'dirt[minecraft:custom_name="Kept"]', "dirt", 3, "blue_dye", 2),
        ("custom", 'dirt[minecraft:custom_data={keep:73}]', "dirt", 3, "blue_dye", 2),
        ("damaged", 'bow[minecraft:damage=25]', "bow", 1, "black_dye", 1),
        ("enchanted", 'bow[minecraft:enchantments={power:1}]', "bow", 1, "black_dye", 1),
    ]:
        s.clear()
        s.give(0, stack, amount)
        s.open()
        s.place()
        s.slot(0, output, n)
        s.state(label + "_before")
        s.choose(1)
        s.slot(0, output, n)
        s.slot(1, name, amount)
        s.cursor()
        s.state(label + "_after")
        s.key("j")
        s.close()
        s.inventory(0, name, amount, label.upper() + "_RETURNED")
        s.server_check(f"if items entity {s.player} hotbar.0 minecraft:{stack}", label.upper() + "_INTACT")
        s.absent(output, label.upper() + "_NO_FREE_CRAFT")

    s.clear()
    s.give(0, "dirt", 3)
    s.give(2, "dirt", 5)
    s.open()
    s.place()
    s.choose(1)
    s.slot(0, "blue_dye", 2)
    s.slot(1, "dirt", 3)
    s.slot(39, "dirt", 5)
    s.state("spare_after")
    s.click(0)
    s.cursor(2, "blue_dye")
    s.click(38)
    s.slot(1, "dirt", 2)
    s.slot(39, "dirt", 5)
    s.close()
    s.inventory(2, "dirt", 7, "SPARES_RETURNED")
    s.inventory(1, "blue_dye", 2, "SPARES_DEFAULT")

    s.clear()
    s.give(0, "oak_planks", 2)
    s.give(1, "feather", 2)
    s.give(2, "birch_planks", 2)
    s.open()
    s.place()
    s.place(2, 38)
    s.choose(1, 3)
    s.slot(0, "brown_dye", 1)
    s.slot(1, "oak_planks", 2)
    s.slot(2, "feather", 2)
    s.slot(39, "birch_planks", 2)
    s.close()

    s.clear()
    s.give(0, "dirt", 3)
    s.give(1, "clay_ball", 2)
    s.open()
    s.place()
    s.place(2, 38)
    s.choose(1)
    s.slot(0, "white_dye", 1)
    s.slot(1, "dirt", 3)
    s.slot(2, "clay_ball", 2)
    s.cursor()
    s.close()

    s.clear()
    s.give(0, "dirt", 4)
    s.open()
    s.place()
    s.server(f"give {s.player} cobblestone 2304", 800)
    s.slot(45, "cobblestone", 64)
    s.choose(1)
    s.slot(0, "blue_dye", 2)
    s.slot(1, "dirt", 4)
    s.quick()
    s.slot(1, "dirt", 4)
    s.cursor()
    s.server(f"clear {s.player} cobblestone")
    s.close()
    s.inventory(0, "dirt", 4, "FULL_RETURNED")
    s.absent("red_dye", "FULL_NO_RED")
    s.absent("blue_dye", "FULL_NO_BLUE")

    # Different counts but the same item can fool vanilla's shift loop.
    s.clear()
    s.give(0, "flint", 2)
    s.open()
    s.place()
    s.slot(0, "gray_dye", 1)
    s.choose(1)
    s.slot(0, "gray_dye", 1)
    s.slot(1, "flint", 2)
    s.close()

    s.clear()
    s.give(0, "flint")
    s.open()
    s.place()
    s.choose(1)
    s.slot(0, "gray_dye", 2)
    s.quick()
    s.slot(45, "gray_dye", 2)
    s.empty(0)
    s.empty(1)
    s.close()

    s.clear()
    s.give(0, "dirt", 3)
    s.open()
    s.place()
    s.press()
    s.server(f"recipe take {s.player} choiceproof:dirt_red", 750)
    s.press(297, 51)
    s.slot(0, "blue_dye", 2)
    s.slot(1, "dirt", 3)
    s.cursor()
    s.server(f"recipe give {s.player} choiceproof:dirt_red", 800)
    s.choose(1)
    s.slot(0, "red_dye", 1)
    s.close()
    s.inventory(0, "dirt", 3, "REVOKE_INTACT")
    s.absent("red_dye", "REVOKE_NO_RED")


def components(s):
    """Observe real stack data on the server, including opaque and patched outputs."""
    s.setup()
    # Selecting another plain result must not specialize a named / dyed stack.
    s.give(0, 'leather_chestplate[minecraft:custom_name="Kept",minecraft:custom_data={keep:73}]')
    s.give(1, "red_dye")
    s.open()
    s.place()
    s.place(2, 38)
    s.slot(0, "leather_chestplate", 1)
    s.choose(1)
    s.slot(1, "leather_chestplate", 1)
    s.slot(2, "red_dye", 1)
    s.click(0)
    s.cursor(1, "leather_chestplate")
    s.click(39)
    s.empty(0)
    s.close()
    s.inventory(2, "leather_chestplate", 1, "DYNAMIC_YIELD")
    s.server_check(f'if items entity {s.player} hotbar.2 minecraft:leather_chestplate'
                   '[minecraft:custom_name="Kept",minecraft:custom_data={keep:73}]', "DYNAMIC_DATA")
    s.server_check(f'if data entity {s.player} Inventory[{{Slot:2b}}].components."minecraft:dyed_color"',
                   "DYNAMIC_DYED")
    s.absent("red_dye", "DYNAMIC_DYE_USED")

    # A patched current result suppresses the entire selector. When an
    # alternate turns out to be patched, never continue or reselect it.
    for material, expected in [("brick", "apple"), ("cactus", "bread")]:
        s.clear()
        s.give(0, material, 2)
        s.open()
        s.place()
        s.slot(0, "apple", 1)
        s.choose(1)
        s.slot(0, expected, 1)
        s.slot(1, material, 2)
        s.choose(0 if expected == "bread" else 1)
        s.slot(0, expected, 1)
        s.cursor()
        s.click(0)
        s.cursor(1, expected)
        s.click(38)
        s.slot(1, material, 1)
        s.slot(0, "apple", 1)
        s.close()
        s.inventory(0, material, 1, material.upper() + "_ONE_USED")
        s.inventory(1, expected, 1, material.upper() + "_YIELD")
        # Recipe JSON encodes a small integer as an NBT byte. Check type too.
        s.server_check(f'if items entity {s.player} hotbar.1 minecraft:{expected}'
                       '[minecraft:custom_name="Field sample",minecraft:custom_data={keep:73b}]',
                       material.upper() + "_PATCH")


def other_menus(s):
    """Exercise ordinary clicks on screens the selector must leave alone."""
    s.setup()
    s.give(0, "birch_log", 2)
    s.open()
    s.place()
    s.slot(0, "birch_planks", 4)
    s.choose(1)
    s.slot(1, "birch_log", 2)
    s.quick()
    s.empty(1)
    s.slot(45, "birch_planks", 8)
    s.close()
    s.inventory(8, "birch_planks", 8, "ONE_RECIPE")

    s.clear()
    s.give(0, "dirt", 2)
    s.key("e")
    s.check("container_id", 0)
    s.place(1, 36)
    s.slot(0, "blue_dye", 2)
    s.press(314, 66)
    s.press(327, 44)
    s.slot(0, "blue_dye", 2)
    s.slot(1, "dirt", 2)
    s.click(0)
    s.cursor(2, "blue_dye")
    s.click(37)
    s.close()
    s.inventory(0, "dirt", 1, "SMALL_INPUT")
    s.inventory(1, "blue_dye", 2, "SMALL_YIELD")
    s.absent("red_dye", "SMALL_NO_RED")

    # Incompatible furnace output must block cooking until removed. The
    # server must then credit the vanilla default, with no selector binding.
    s.clear()
    s.server('setblock 0 64 3 furnace[facing=north]{Items:[{Slot:2b,id:"minecraft:lime_dye",count:1}]}')
    s.give(0, "gravel", 2)
    s.give(1, "coal")
    s.open(39)
    s.place(0, 30)
    s.place(1, 31)
    s.press(276, 73)
    s.press(289, 51)
    s.wait(3550)
    s.slot(0, "gravel", 2)
    s.slot(1, "coal", 1)
    s.slot(2, "lime_dye", 1)
    s.click(2)
    s.cursor(1, "lime_dye")
    s.click(32)
    s.wait(7000)
    s.slot(2, "green_dye", 2)
    s.empty(0)
    s.server_check('if data block 0 64 3 RecipesUsed{"choiceproof:gravel_green":2}', "DEFAULT_CREDIT")
    s.server_check('unless data block 0 64 3 RecipesUsed."choiceproof:gravel_lime"', "NO_OTHER_CREDIT")
    s.close()
    s.inventory(2, "lime_dye", 1, "INCOMPATIBLE_INTACT")


def shapes(s):
    s.setup()
    # The two gray recipes collapse to one tile. A stray duplicate would
    # put a gray tile under this click instead of the white yield.
    s.give(0, "spider_eye", 2)
    s.open()
    s.place(9)
    s.slot(0, "gray_dye", 1)
    s.choose(1)
    s.slot(0, "white_dye", 3)
    s.slot(9, "spider_eye", 2)
    s.quick()
    s.slot(45, "white_dye", 3)
    s.slot(9, "spider_eye", 1)
    s.slot(0, "white_dye", 3)
    s.close()
    s.inventory(8, "white_dye", 3, "DUPLICATE_MERGED")

    # Translated shape with a hole, reflected across the vertical axis.
    s.clear()
    s.give(0, "clay_ball", 2)
    s.give(1, "feather", 2)
    s.give(2, "clay_ball", 2)
    s.open()
    for cell, source in [(5, 37), (6, 38), (8, 39)]:
        s.place(cell, source)
    s.slot(0, "sandstone", 1)
    s.choose(0)
    s.slot(0, "red_sandstone", 1)
    s.empty(9)
    for cell, item in [(5, "clay_ball"), (6, "feather"), (8, "clay_ball")]:
        s.slot(cell, item, 2)
    s.quick()
    s.slot(45, "red_sandstone", 1)
    s.slot(0, "red_sandstone", 1)
    s.empty(9)
    for cell, item in [(5, "clay_ball"), (6, "feather"), (8, "clay_ball")]:
        s.slot(cell, item, 1)
    s.close()
    s.inventory(8, "red_sandstone", 1, "REFLECTION")
    s.absent("sandstone", "NO_WRONG_RESULT")

    # Offhand items are outside the 36 player inventory slots in this menu.
    for selected in (False, True):
        label = "CHOSEN" if selected else "DEFAULT"
        s.clear()
        s.give(0, "dirt", 3)
        s.server(f"item replace entity {s.player} weapon.offhand with minecraft:dirt 4")
        s.open()
        s.place()
        if selected:
            s.choose(1)
        s.slot(0, "red_dye" if selected else "blue_dye", 1 if selected else 2)
        s.slot(1, "dirt", 3)
        s.cursor()
        s.server_check(f"if items entity {s.player} weapon.offhand minecraft:dirt[minecraft:count=4]",
                       label + "_OFFHAND_UNCHANGED")
        s.close()
        # Returning the inputs on close merges them into the offhand in vanilla.
        s.server_check(f"if items entity {s.player} weapon.offhand minecraft:dirt[minecraft:count=7]",
                       label + "_OFFHAND_RETURN")
        s.absent("dirt", label + "_NO_EXTRA_DIRT")
        s.absent("red_dye", label + "_NO_FREE_ITEM")


def refusal(s):
    """The same shaped display as in shapes(), but one cell is an empty tag."""
    s.setup()
    s.give(0, "clay_ball", 2)
    s.give(1, "feather", 2)
    s.give(2, "clay_ball", 2)
    s.server("recipe take Amber choiceproof:hole_b")
    s.server("recipe give Amber choiceproof:hole_b")
    s.open()
    for cell, source in [(5, 37), (6, 38), (8, 39)]:
        s.place(cell, source)
    s.slot(0, "sandstone", 1)
    s.state("refusal_before")
    s.press()
    s.move()
    s.shot("unavailable_display")
    s.press(271, 51)
    s.wait(2500)
    s.state("refusal_after")
    s.slot(0, "sandstone", 1)
    s.empty(9)
    s.cursor()
    for cell, item in [(5, "clay_ball"), (6, "feather"), (8, "clay_ball")]:
        s.slot(cell, item, 2)
    s.click(0)
    s.cursor(1, "sandstone")
    s.click(40)
    s.slot(40, "sandstone", 1)
    s.close()
    s.inventory(3, "sandstone", 1, "DEFAULT_STILL_WORKS")
    s.absent("red_sandstone", "NO_REFUSED_OUTPUT")


def capacity(s):
    """One available inventory slot, a full input stack and a changing capacity."""
    s.setup()
    s.give(0, "dirt", 64)
    s.open()
    s.place()
    s.server(f"give {s.player} cobblestone 2240", 750)
    s.slot(35, "cobblestone", 64)
    s.empty(36)
    s.slot(45, "cobblestone", 64)
    s.slot(1, "dirt", 64)
    s.slot(0, "blue_dye", 2)
    s.choose(1)
    s.slot(1, "dirt", 64)
    s.slot(0, "red_dye", 1)
    s.quick()
    s.slot(36, "red_dye", 1)
    s.slot(1, "dirt", 63)
    s.slot(0, "blue_dye", 2)
    s.state("at_capacity")
    # The only free slot is filled. No spare space to risk placement or
    # collect the two blue items. Vanilla must leave the entire grid intact.
    s.choose(1)
    s.quick()
    s.slot(1, "dirt", 63)
    s.slot(0, "blue_dye", 2)
    s.slot(36, "red_dye", 1)
    s.cursor()
    s.server(f"clear {s.player} cobblestone", 800)
    s.choose(1)
    s.slot(0, "red_dye", 1)
    s.quick()
    s.slot(1, "dirt", 62)
    s.slot(0, "red_dye", 1)
    s.slot(36, "red_dye", 2)
    s.choose(0)
    s.slot(0, "blue_dye", 2)
    s.quick()
    s.empty(0)
    s.empty(1)
    s.cursor()
    s.close()
    s.absent("dirt", "ALL_64_INPUTS_USED")
    s.server("scoreboard objectives add pm_count dummy")
    for dye, total in [("blue_dye", 124), ("red_dye", 2)]:
        s.server(f"execute store result score #yield pm_count run clear {s.player} minecraft:{dye} 0")
        s.server_check(f"if score #yield pm_count matches {total}", "EXACT_" + dye.upper())


def pressure(s):
    """Alternate a reflected shaped result and a shapeless one for eight yields."""
    s.setup()
    s.give(0, "clay_ball", 9)
    s.give(1, "dirt", 9)
    s.open()
    s.place(5)
    s.place(6, 38)
    s.slot(0, "white_dye", 1)
    for n in range(8, 0, -1):
        s.choose(1)
        s.slot(0, "yellow_dye", 2)
        s.slot(5, "clay_ball", n + 1)
        s.slot(6, "dirt", n + 1)
        s.quick()
        s.slot(5, "clay_ball", n)
        s.slot(6, "dirt", n)
        s.slot(45, "yellow_dye", 2 * (9 - n))
        s.slot(0, "yellow_dye", 2)
        s.add("wait", frames=2)
        s.state("yellow_" + str(n))
        s.choose(0)
        s.slot(0, "white_dye", 1)
        s.state("white_" + str(n))
        s.slot(5, "clay_ball", n)
        s.slot(6, "dirt", n)
        s.cursor()
    s.quick()
    s.empty(0)
    s.empty(5)
    s.empty(6)
    s.close()
    s.inventory(8, "yellow_dye", 16, "ALL_8_PAIRED_YIELDS")
    s.inventory(7, "white_dye", 1, "ONE_WHITE")
    s.absent("dirt", "NO_DIRT")
    s.absent("clay_ball", "NO_CLAY")


def transactions(s):
    """Conflicts with overlapping ingredients, two containers and late spares."""
    s.setup()

    # The broader ingredient comes first in both displays. Only birch can
    # satisfy that first entry once the exact oak requirement is accounted for.
    s.give(0, "oak_planks", 2)
    s.give(1, "birch_planks", 2)
    s.open()
    s.place()
    s.place(9, 38)
    s.slot(0, "black_dye", 1)
    s.state("overlap_before")
    s.choose(1)
    s.slot(0, "yellow_dye", 2)
    s.slot(1, "oak_planks", 2)
    s.slot(9, "birch_planks", 2)
    s.state("overlap_after")
    s.quick()
    s.slot(45, "yellow_dye", 2)
    s.slot(0, "yellow_dye", 2)
    s.slot(1, "oak_planks", 1)
    s.slot(9, "birch_planks", 1)
    s.quick()
    s.slot(45, "yellow_dye", 4)
    s.empty(0)
    s.empty(1)
    s.empty(9)
    s.close()
    s.inventory(8, "yellow_dye", 4, "OVERLAP_EXACT")
    for item in ("oak_planks", "birch_planks", "black_dye"):
        s.absent(item, "OVERLAP_NO_" + item.upper())

    # Two different container items should each return one empty bucket.
    s.clear()
    s.give(0, "milk_bucket")
    s.give(1, "water_bucket")
    s.open()
    s.place(3)
    s.place(7, 38)
    s.slot(0, "blue_dye", 1)
    s.state("two_before")
    s.choose(1)
    s.slot(0, "red_dye", 2)
    s.slot(3, "milk_bucket", 1)
    s.slot(7, "water_bucket", 1)
    s.state("two_after")
    s.quick()
    s.slot(3, "bucket", 1)
    s.slot(7, "bucket", 1)
    s.slot(45, "red_dye", 2)
    s.empty(0)
    s.close()
    s.inventory(0, "bucket", 2, "TWO_REMAINDERS")
    s.inventory(8, "red_dye", 2, "TWO_YIELD")
    for item in ("milk_bucket", "water_bucket", "blue_dye"):
        s.absent(item, "TWO_NO_" + item.upper())

    # A server-granted spare between opening and selecting invalidates the
    # strip. A second grant after selection must also inhibit re-selection.
    s.clear()
    s.give(0, "dirt", 3)
    s.open()
    s.place()
    s.press()
    s.give(2, "dirt", 5)
    s.slot(39, "dirt", 5)
    s.wait(500)
    s.state("late_spare_before")
    s.press(297, 51)
    s.slot(0, "blue_dye", 2)
    s.slot(1, "dirt", 3)
    s.slot(39, "dirt", 5)
    s.cursor()
    s.state("late_spare_after")
    s.give(2, "paper")
    s.slot(39, "paper", 1)
    s.choose(1)
    s.slot(0, "red_dye", 1)
    s.give(2, "dirt", 5)
    s.slot(39, "dirt", 5)
    s.slot(0, "red_dye", 1)
    s.click(0)
    s.cursor(1, "red_dye")
    s.slot(0, "blue_dye", 2)
    s.slot(1, "dirt", 2)
    s.slot(39, "dirt", 5)
    s.click(38)
    s.wait(600)
    s.slot(0, "blue_dye", 2)
    s.close()
    s.inventory(1, "red_dye", 1, "LATE_SELECTED")
    s.inventory(2, "dirt", 7, "LATE_NO_FILL")
    s.absent("blue_dye", "LATE_NO_EXTRA")


def isolation(s):
    first = s.player == "Amber"
    s.setup()
    s.barrier("setup_complete")
    if first:
        s.server("fill -3 63 -3 3 63 9 stone")
        s.server("fill -3 64 -3 3 68 9 air")
        s.server("setblock 0 64 3 crafting_table")
    s.barrier("shared_table")
    # Both clients interact with the very same block from opposite sides.
    pose = "0.5 64 0.5 0 20" if first else "0.5 64 6.5 180 20"
    s.server(f"tp {s.player} {pose}", 600)
    s.give(0, "dirt", 4)
    s.open()
    s.place()
    s.slot(0, "blue_dye", 2)
    s.barrier("both_open")
    if first:
        s.choose(1)
    s.barrier("one_changed")
    own, n = ("red_dye", 1) if first else ("blue_dye", 2)
    other = "blue_dye" if first else "red_dye"
    s.slot(0, own, n)
    s.slot(1, "dirt", 4)
    s.state("own_selection")
    s.click(0)
    s.cursor(n, own)
    s.click(38)
    s.slot(38, own, n)
    s.slot(1, "dirt", 3)
    s.slot(0, own, n)
    s.barrier("both_crafted")
    s.close()
    s.inventory(1, own, n, "OWN_ONLY")
    s.absent(other, "NO_CROSS_PLAYER")
    s.inventory(0, "dirt", 3, "RETURNED")
    s.open()
    s.place()
    s.slot(0, "blue_dye", 2)
    s.press()
    s.barrier("before_reload")
    if first:
        s.server("reload", 4000)
    s.barrier("after_reload")
    s.slot(1, "dirt", 3)
    s.cursor()
    s.close()
    s.barrier("before_restart")
    if first:
        s.add("restart_server", mode="clean", flush=True, timeout_ms=90000)
    s.barrier("after_restart")
    s.add("reconnect", timeout_ms=100000)
    s.barrier("reconnected")
    s.inventory(1, own, n, "PERSISTED")
    s.inventory(0, "dirt", 3, "INPUTS_PERSISTED")
    s.absent(other, "RESTART_ISOLATED")
    s.server(f"tp {s.player} {pose}", 600)
    s.open()
    s.place()
    s.slot(0, "blue_dye", 2)
    s.state("restart_default")
    s.choose(1)
    s.slot(0, "red_dye", 1)
    s.slot(1, "dirt", 3)
    s.close()
    s.inventory(0, "dirt", 3, "NO_DUPLICATION")
    s.inventory(1, own, n, "NO_FREE_RESTART_CRAFT")


def api_probe(s):
    """Bypass selector guards using only the disposable probe and synthetic items."""
    s.setup()
    s.give(0, "dirt", 3)
    s.open()
    s.place(7)
    s.slot(0, "blue_dye", 2)
    s.key("k")
    s.slot(0, "red_dye", 1)
    s.slot(7, "dirt", 3)
    s.witness("chosen", "grid=3 input=dirt x3 slot=6 meta=0 output=red x1 match=blue")
    s.quick()
    s.slot(0, "blue_dye", 2)
    s.slot(7, "dirt", 2)
    s.slot(45, "red_dye", 1)
    s.close()

    s.clear()
    s.give(0, "dirt", 3)
    s.give(2, "dirt", 5)
    s.open()
    s.place()
    s.key("k")
    s.slot(1, "dirt", 4)
    s.slot(39, "dirt", 4)
    s.state("spare_moved")
    s.close()

    for label, base, item, n in [
        ("named", "dirt", 'dirt[minecraft:custom_name="Kept"]', 2),
        ("damaged", "bow", "bow[minecraft:damage=25]", 1),
        ("enchanted", "bow", "bow[minecraft:enchantments={power:1}]", 1),
    ]:
        s.clear()
        s.give(0, item, n)
        s.open()
        s.place()
        s.key("l" if base == "bow" else "k")
        s.empty(0)
        s.empty(1)
        s.slot(37, base, n)
        s.state(label + "_ejected")
        s.close()
        s.server_check(f"if items entity {s.player} hotbar.0 minecraft:{item}", label.upper() + "_RETURNED")

    s.clear()
    s.give(0, "dirt", 2)
    s.key("e")
    s.check("container_id", 0)
    s.place(1, 36)
    s.slot(0, "blue_dye", 2)
    s.key("k")
    s.witness("inventory", "grid=2 input=dirt x2 slot=0 meta=0 output=blue x2 match=blue")
    s.slot(0, "blue_dye", 2)
    s.slot(1, "dirt", 2)
    s.close()

    s.clear()
    s.server("setblock 0 64 3 furnace[facing=north]")
    s.give(0, "gravel", 2)
    s.give(1, "coal")
    s.open(39)
    s.place(0, 30)
    s.key("k")
    s.witness("lime_request", "furnace input=gravel x2 output=empty match=green ticks=60")
    s.place(1, 31)
    s.wait(6800)
    s.slot(2, "green_dye", 2)
    s.empty(0)
    s.witness("cooked", "furnace input=empty output=green x2")
    s.server_check('if data block 0 64 3 RecipesUsed{"choiceproof:gravel_green":2}', "GREEN_CREDIT")
    s.server_check('unless data block 0 64 3 RecipesUsed."choiceproof:gravel_lime"', "NO_LIME_CREDIT")
    s.close()


def suite(s):
    """Replay independent cases in one game, ending with the furnace."""
    for run in (basic, guards, components, shapes, other_menus):
        run(s)


def smithing(s):
    s.setup()
    s.server("setblock 0 64 3 smithing_table")
    patch = '[minecraft:custom_name="Kept",minecraft:enchantments={sharpness:1}]'
    for label, suffix in [("plain", ""), ("patched", patch)]:
        s.clear()
        s.give(0, "paper")
        s.give(1, "diamond_sword" + suffix)
        s.give(2, "gold_ingot")
        s.open(40)
        for i in range(3):
            s.place(i, i + 31)
        s.slot(3, "golden_sword", 1)
        s.state("smith_" + label + "_before")
        s.key("k")
        s.wait(1200)
        s.add("logs_contains", target="client",
              pattern="SMITH_PROOF matches=2 requested=iron queued=true patched=" + str(bool(suffix)).lower())
        s.state("smith_" + label + "_after")
        s.slot(3, "golden_sword", 1)
        for i, item in enumerate(["paper", "diamond_sword", "gold_ingot"]):
            s.slot(i, item, 1)
        s.click(3)
        s.cursor(1, "golden_sword")
        s.click(34)
        s.slot(34, "golden_sword", 1)
        for i in range(4):
            s.empty(i)
        s.close()
        s.inventory(3, "golden_sword", 1, "SMITH_DEFAULT_" + label)
        s.absent("iron_sword", "SMITH_NO_ALT_" + label)
        if suffix:
            s.server_check(f"if items entity {s.player} hotbar.3 minecraft:golden_sword" + suffix,
                           "SMITH_COMPONENTS_INTACT")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    for name, build in [
        ("basic", basic), ("guards", guards), ("probe", api_probe),
        ("standalone", basic), ("refusal", refusal), ("capacity", capacity),
        ("components", components), ("other", other_menus), ("shapes", shapes),
        ("suite", suite), ("smithing", smithing), ("transactions", transactions),
        ("pressure", pressure),
        ("control", control), ("vanilla", lambda s: control(s, vanilla=True)),
        ("viewer", lambda s: basic(s, viewer=True)),
    ]:
        scenario = Scenario(name)
        build(scenario)
        scenario.write(args.directory)
    for who, x in [("Amber", -5), ("Cobalt", 5)]:
        scenario = Scenario("isolation", who, x)
        isolation(scenario)
        scenario.write(args.directory)


if __name__ == "__main__":
    main()
