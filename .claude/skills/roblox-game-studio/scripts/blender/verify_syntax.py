"""Static syntax check for the Blender generator scripts (does not require bpy)."""
import ast
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = [
    HERE / "rbx_character.py",
    HERE / "rbx_r6kit.py",
    HERE / "rbx_blender.py",
    HERE / "example_shadow_mage_premium.py",
]
for path in FILES:
    ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    print("OK:", path.name)
