# GDScript patterns

Copy these shapes instead of inventing new ones. They are checked against Godot 4.7 with the project's warnings-as-errors settings and gdlint rules.

## Reuse before building

Before writing a general-purpose system, look in this order and use the first good fit:

1. **Godot built-ins:** `Tween`, `AnimationTree`, `AStarGrid2D` and navigation, `TileMapLayer`, `ResourceSaver` and `ConfigFile`, `TranslationServer`, `InputMap`, `Theme`, `MultiplayerAPI`.
2. **A maintained addon** from the Godot Asset Library or GitHub for common needs such as dialogue, state machines and behavior trees, input remapping, camera effects or debug consoles.

Adopt an addon only when all of these hold:

- It supports the project's Godot version.
- It has a permissive license (MIT, Apache-2.0, BSD, zlib or CC0).
- It has had commits or a release in about the last year, and its issues get answers.
- It has tests or wide use.
- It does not need editor-only code at runtime.

To adopt one:

1. Vendor it at a pinned version under `addons/<name>/`. Do not download it at runtime.
2. Record name, version, URL and license in `assets/LICENSES.md`.
3. Note the alternatives you considered in the spec or ADR.
4. Keep game rules behind a small project-owned class, so you can replace the addon.
5. Do not edit vendored code. If you must patch it, record the patch in `assets/LICENSES.md`.

Build it yourself when:

- the system is the game's core mechanic or differentiator,
- no candidate meets these criteria, or
- the dependency is larger than the feature, for example a 20-line helper.

## Layout

| Path | Contents |
|---|---|
| `src/game/state/`, `src/sim/` | Plain `RefCounted` data and rules; no nodes |
| `src/game/commands/` | One `GameCommand` subclass per player or system action |
| `src/game/clock/`, `src/game/random/` | `GameClock`, `SeededRng` |
| `src/ui/`, `src/world/` | Nodes that read state and send commands |
| `tests/unit/<same path>/` | GdUnit4 suites mirroring the source path |

## State, commands and bus

```gdscript
class_name GameState
extends RefCounted
## Plain data for the rules. Saves use to_dict/from_dict with a version for migrations.

const VERSION: int = 1

var coins: int = 0


func to_dict() -> Dictionary:
	return {"version": VERSION, "coins": coins}


static func from_dict(data: Dictionary) -> GameState:
	var state := GameState.new()
	# Assigning a Variant to a typed property converts it without an unsafe-call warning.
	state.coins = data.get("coins", 0)
	return state
```

```gdscript
class_name GameCommand
extends RefCounted
## Base for every state change. Subclasses override validate and apply.


## Returns "" when allowed, otherwise a translation key explaining the rejection.
func validate(_state: GameState) -> String:
	return ""


func apply(_state: GameState) -> void:
	push_error("GameCommand.apply must be overridden")
```

```gdscript
class_name SpendCoinsCommand
extends GameCommand

var amount: int


func _init(amount_value: int) -> void:
	amount = amount_value


func validate(state: GameState) -> String:
	if amount <= 0:
		return "ERR_INVALID_AMOUNT"
	if state.coins < amount:
		return "ERR_NOT_ENOUGH_COINS"
	return ""


func apply(state: GameState) -> void:
	state.coins -= amount
```

```gdscript
class_name CommandBus
extends RefCounted
## Single entry point for state changes; UI and world never write GameState directly.

signal state_changed(command: GameCommand)

var state: GameState


func _init(initial_state: GameState) -> void:
	state = initial_state


## Returns "" on success; otherwise the rejection key, and state is untouched.
func execute(command: GameCommand) -> String:
	var reason: String = command.validate(state)
	if reason.is_empty():
		command.apply(state)
		state_changed.emit(command)
	return reason
```

## Time and randomness

```gdscript
class_name GameClock
extends RefCounted
## Game time moves only through advance(); tests and fast simulation drive it directly.

var seconds: float = 0.0


func advance(delta: float) -> void:
	assert(delta >= 0.0, "Time cannot go backwards")
	seconds += delta
```

```gdscript
class_name SeededRng
extends RefCounted
## One stream per subsystem, so a new roll in one system never shifts another.

var _rng := RandomNumberGenerator.new()


func _init(world_seed: int, stream: String) -> void:
	_rng.seed = hash("%d:%s" % [world_seed, stream])


func roll_int(from: int, to: int) -> int:
	return _rng.randi_range(from, to)


func roll_chance(probability: float) -> bool:
	return _rng.randf() < probability
```

Save `_rng.state` with the game state when runs must resume exactly.

## Presentation node

```gdscript
extends Control
## Reads state and sends commands; never mutates GameState.

@export var cost: int = 5

var _bus: CommandBus

@onready var _coins_label: Label = %CoinsLabel
@onready var _buy_button: Button = %BuyButton


func _ready() -> void:
	_buy_button.pressed.connect(_on_buy_pressed)
	if _bus != null:
		_refresh()


func setup(bus: CommandBus) -> void:
	_bus = bus
	_bus.state_changed.connect(_on_state_changed)
	if is_node_ready():
		_refresh()


func _on_buy_pressed() -> void:
	var reason: String = _bus.execute(SpendCoinsCommand.new(cost))
	_buy_button.tooltip_text = tr(reason) if not reason.is_empty() else ""


func _on_state_changed(_command: GameCommand) -> void:
	_refresh()


func _refresh() -> void:
	_coins_label.text = tr("HUD_COINS") % _bus.state.coins
```

## Test

```gdscript
extends GdUnitTestSuite


func test_rejected_command_leaves_state_untouched() -> void:
	var state := GameState.new()
	state.coins = 3
	var bus := CommandBus.new(state)
	assert_str(bus.execute(SpendCoinsCommand.new(5))).is_equal("ERR_NOT_ENOUGH_COINS")
	assert_int(state.coins).is_equal(3)


func test_same_seed_and_stream_repeat() -> void:
	var first := SeededRng.new(42, "loot")
	var second := SeededRng.new(42, "loot")
	for _i: int in 20:
		assert_int(first.roll_int(0, 100)).is_equal(second.roll_int(0, 100))
```

Suites run in parallel engines in any order: never depend on another suite's state, and write files only under `user://` or a unique temporary path. Keep each suite fast; `tools/test.sh` prints the slowest files. Name tests after the behavior they prove. Cover the rejection path, boundaries (zero, maximum, empty) and determinism, not just the happy path.

## Traps

- `:=` cannot infer from a Variant: write `var hp: int = data["hp"]`, not `var hp := data["hp"]`.
- Use typed collections (`Array[Enemy]`, `Dictionary[StringName, int]`) and `as` casts for nodes from `get_node`; prefer typed `@onready` with `%UniqueName`.
- Never wait on real time in tests; advance a `GameClock`.
- Signals go up, calls go down: children emit, parents call methods.
- Do not name methods after global functions (`print`, `str`, `load`, `range`).
- Check uncertain signatures with `bash tools/dump_api.sh` instead of guessing.
- A `"\0"` inside an array literal can silently break the whole literal; build control characters with `String.chr(n)`.
- `InputEvent.device` defaults to 0, so InputMap joypad events bind only the first controller; set `device = -1` (all devices).
- `JSON.parse` returns every number as `float`, and integers above 2^53 lose precision: assign to a typed `int` on load (as in `from_dict` above) and keep large ids as strings.
- A lambda connected to another object's signal must not capture a node that may be freed: capture `weakref(node)` and resolve with `get_ref()`.
- Two scripts calling each other's static functions keep both loaded and leak at exit; keep dependencies one-way.
- Deterministic simulation stays on the main thread. On Windows, math such as `exp()` on a `WorkerThreadPool` thread can differ in the last bits from the main thread and break replays. Slice long work into budgeted steps per frame instead.
- Godot 4.4+ writes a `.uid` file next to each new script. Commit it with the script, or other checkouts and the gate see untracked churn.
- A JSON round trip can move a float by one ulp. Compare reloaded saves with a small tolerance, or compare both sides after the same round trip, never raw float equality.
- When a refactor moves or renames a function, search every caller (`grep -rn "name("`) before committing. A missed caller is a parse error that fails every script depending on that file.
- `String.hash()` is djb2: ids that differ by one give hashes that differ linearly, so two traits derived from the same hash correlate (neighbours sound and behave alike). For per-entity variety, seed a `RandomNumberGenerator` with the hash and draw each trait with `randf()`.
- gdlint enforces class order (signals, then consts, then vars) and cannot parse a one-line lambda containing `if`; put new members in their section and use a named method instead.
- When inserting code above an existing function, keep its `##` doc comment attached to it; new code dropped between the comment and the `func` silently re-assigns the documentation.
