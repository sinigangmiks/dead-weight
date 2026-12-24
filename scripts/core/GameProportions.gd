class_name GameProportions
extends RefCounted

## Exact viewport, arena floor, and fighter scale constants from docs/ART_BIBLE.md.

const VIEWPORT_W: int = 1280
const VIEWPORT_H: int = 720
const FLOOR_Y: float = 610.0

# 17-index LUT sprite pipeline proportions.
const FIGHTER_CELL_PX: int = 128
const FIGHTER_CORE_H_PX: int = 96
const FIGHTER_SCALE: int = 2
const FIGHTER_RENDER_H_PX: float = 192.0  # 96 * 2 -> occupies Y = 418..610
const FIGHTER_HEAD_TOP_Y: float = FLOOR_Y - FIGHTER_RENDER_H_PX

# Calm midground band for arena readability.
const MIDGROUND_TOP_Y: float = 340.0
const MIDGROUND_BOTTOM_Y: float = FLOOR_Y

# Mobile touch & cutout safety.
const MIN_TOUCH_TARGET_PX: float = 48.0
const SAFE_TOP_MIN_PX: float = 44.0

# 17-index red-channel encoding: index i (0..16) -> Red byte i * 15 + 7.
const LUT_ENTRY_COUNT: int = 17
const LUT_STEP: int = 15
const LUT_CENTER_OFFSET: int = 7
