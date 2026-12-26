extends Node
## EconomyManager: Handles INR wallet, gang resources, fuel & ticket payments atomically.

signal balance_changed(new_balance_inr: int)
signal transaction_failed(reason: String)

var balance_inr: int = 15000
var gang_reputation: int = 10

func set_balance(amount: int) -> void:
	balance_inr = maxi(0, amount)
	balance_changed.emit(balance_inr)

func can_afford(cost_inr: int) -> bool:
	return cost_inr >= 0 and balance_inr >= cost_inr

func spend(cost_inr: int, _reason: String = "") -> bool:
	if cost_inr < 0:
		transaction_failed.emit("Invalid negative cost")
		return false
	if not can_afford(cost_inr):
		transaction_failed.emit("Insufficient INR balance")
		return false
	balance_inr -= cost_inr
	balance_changed.emit(balance_inr)
	return true

func credit(amount_inr: int, _reason: String = "") -> void:
	if amount_inr <= 0:
		return
	balance_inr += amount_inr
	balance_changed.emit(balance_inr)

func add_reputation(amount: int) -> void:
	gang_reputation = maxi(0, gang_reputation + amount)
