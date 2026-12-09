class_name PlaceholderArt
extends RefCounted
## Generates throwaway pixel textures at runtime for the performance spike.
## NOT production art: it only exists so the benchmark draws a realistic
## amount of layered, alpha-blended sprites. Real art starts in Bucket 2.


static func _img(w: int, h: int) -> Image:
	var img := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	return img


static func _disc(img: Image, cx: int, cy: int, r: int, c: Color) -> void:
	for dy in range(-r, r + 1):
		var half := int(sqrt(float(r * r - dy * dy)))
		var y := cy + dy
		if y < 0 or y >= img.get_height():
			continue
		var x0 := clampi(cx - half, 0, img.get_width() - 1)
		var x1 := clampi(cx + half, 0, img.get_width() - 1)
		img.fill_rect(Rect2i(x0, y, x1 - x0 + 1, 1), c)


## A repeating strip of tree silhouettes for one parallax layer.
static func tree_layer(width: int, height: int, color: Color, trees: int, seed_value: int,
		trunk_w: Vector2i, canopy_r: Vector2i) -> ImageTexture:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var img := _img(width, height)
	# Rolling ground silhouette.
	for x in width:
		var g := int(height * 0.82 + sin(x * 0.013 + seed_value) * 6.0 + sin(x * 0.041) * 3.0)
		img.fill_rect(Rect2i(x, g, 1, height - g), color)
	for i in trees:
		var x := int(float(i) / trees * width + rng.randi_range(-20, 20))
		var tw := rng.randi_range(trunk_w.x, trunk_w.y)
		var top := rng.randi_range(int(height * 0.15), int(height * 0.45))
		# Slightly wobbling trunk so it is not a ruler-straight rectangle.
		for y in range(top, height):
			var wob := int(sin(y * 0.05 + i) * 2.0)
			img.fill_rect(Rect2i(wrapi(x + wob, 0, width - tw), y, tw, 1), color)
		var cr := rng.randi_range(canopy_r.x, canopy_r.y)
		for k in 5:
			_disc(img, wrapi(x + rng.randi_range(-cr, cr), cr, width - cr), top + rng.randi_range(-cr / 2, cr / 3), cr, color)
	return ImageTexture.create_from_image(img)


static func sky(width: int, height: int) -> ImageTexture:
	var img := _img(width, height)
	var top := Color("0b1026")
	var bottom := Color("2a3f6b")
	for y in height:
		# Banded gradient (8 steps) instead of a smooth one, to stay pixel-art.
		var t := floorf(float(y) / height * 8.0) / 8.0
		img.fill_rect(Rect2i(0, y, width, 1), top.lerp(bottom, t))
	_disc(img, int(width * 0.78), int(height * 0.16), 22, Color("cfe6ff"))
	_disc(img, int(width * 0.78) + 6, int(height * 0.16) - 4, 18, Color("a9c8f0"))
	return ImageTexture.create_from_image(img)


static func ground(width: int, height: int) -> ImageTexture:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var img := _img(width, height)
	img.fill_rect(Rect2i(0, 0, width, height), Color("1d2b22"))
	img.fill_rect(Rect2i(0, 0, width, 3), Color("3f6b3a"))
	for i in width / 3:
		var x := rng.randi_range(0, width - 1)
		var h := rng.randi_range(2, 6)
		img.fill_rect(Rect2i(x, 0, 1, 1), Color("5a8f45"))
		img.fill_rect(Rect2i(x, maxi(0, 3 - h), 1, h), Color("4f7a3a"))
	return ImageTexture.create_from_image(img)


static func mushroom() -> ImageTexture:
	var img := _img(24, 32)
	img.fill_rect(Rect2i(10, 12, 4, 20), Color("8a6a52"))
	img.fill_rect(Rect2i(11, 12, 1, 20), Color("b08c6a"))
	_disc(img, 12, 11, 10, Color("3d4f8a"))
	img.fill_rect(Rect2i(2, 11, 21, 4), Color(0, 0, 0, 0))
	img.fill_rect(Rect2i(3, 11, 19, 2), Color("ffc65a"))
	img.fill_rect(Rect2i(4, 13, 17, 1), Color("ff9f3a"))
	for p in [Vector2i(8, 5), Vector2i(14, 4), Vector2i(17, 8), Vector2i(6, 9)]:
		img.set_pixelv(p, Color("6ef2e1"))
	return ImageTexture.create_from_image(img)


static func trunk(h: int) -> ImageTexture:
	var img := _img(28, h)
	for y in h:
		var wob := int(sin(y * 0.07) * 2.0)
		img.fill_rect(Rect2i(6 + wob, y, 16, 1), Color("2b2030"))
		img.fill_rect(Rect2i(8 + wob, y, 2, 1), Color("3d3048"))
	return ImageTexture.create_from_image(img)


static func player() -> ImageTexture:
	# Hooded forager silhouette with basket — matches the Art Bible's direction.
	var img := _img(20, 40)
	_disc(img, 10, 9, 7, Color("5b3a6e"))            # hood
	img.fill_rect(Rect2i(7, 8, 6, 5), Color("f1d3b3")) # face
	img.set_pixel(8, 10, Color("1b1f4a"))
	img.set_pixel(11, 10, Color("1b1f4a"))
	img.fill_rect(Rect2i(4, 15, 12, 14), Color("6b4c9a")) # cloak
	img.fill_rect(Rect2i(5, 22, 10, 7), Color("f4e4c1"))  # apron
	img.fill_rect(Rect2i(14, 14, 5, 9), Color("8a6a3a"))  # basket
	img.fill_rect(Rect2i(6, 29, 3, 10), Color("3b2418"))
	img.fill_rect(Rect2i(11, 29, 3, 10), Color("3b2418"))
	return ImageTexture.create_from_image(img)


static func dot(size: int = 2) -> ImageTexture:
	var img := _img(size, size)
	img.fill(Color.WHITE)
	return ImageTexture.create_from_image(img)


static func light_texture(size: int = 128) -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	g.add_point(0.45, Color(1, 1, 1, 0.55))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = size
	t.height = size
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	return t
