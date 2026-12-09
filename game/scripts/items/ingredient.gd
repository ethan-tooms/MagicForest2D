class_name Ingredient
extends Resource
## FS-5: one kind of ingredient. Quality and freshness (GDD) come later; `tags` leaves room for properties.

@export var id: StringName
@export var display_name: String
@export var icon: Texture2D
@export_enum("common", "uncommon", "rare") var rarity := "common"
@export var tags: PackedStringArray = []
