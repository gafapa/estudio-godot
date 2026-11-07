# GDScript patterns

Copy these shapes instead of inventing new ones. They are checked against Godot 4.7 with the project's warnings-as-errors settings and gdlint rules.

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

Name tests after the behavior they prove. Cover the rejection path, boundaries (zero, maximum, empty) and determinism, not just the happy path.

## Traps

- `:=` cannot infer from a Variant: write `var hp: int = data["hp"]`, not `var hp := data["hp"]`.
- Use typed collections (`Array[Enemy]`, `Dictionary[StringName, int]`) and `as` casts for nodes from `get_node`; prefer typed `@onready` with `%UniqueName`.
- Never wait on real time in tests; advance a `GameClock`.
- Signals go up, calls go down: children emit, parents call methods.
- Do not name methods after global functions (`print`, `str`, `load`, `range`).
- Check uncertain signatures with `bash tools/dump_api.sh` instead of guessing.
