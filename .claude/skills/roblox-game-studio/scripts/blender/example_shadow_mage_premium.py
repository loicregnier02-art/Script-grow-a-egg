"""Premium shadow mage geometry example for the R6 Roblox pipeline.

Run with Blender in background mode from this directory:
blender -b --python example_shadow_mage_premium.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # was missing: ModuleNotFoundError rbx_blender
from rbx_blender import reset, painted, preview
from rbx_character import Character, premium_coat, hood, hair_premium, premium_materials

OUT = os.environ.get("RBX_OUT", os.path.abspath("../../out/shadow_mage_premium"))
reset()
m = premium_materials("ShadowMage")
ch = Character("ShadowMage")
ch.body(torso=m["cloth"], arms=m["cloth"], legs=m["leather"], head=m["cloth"])

ch.add("Torso", "coat", premium_coat(
    "ShadowCoat", m["cloth"], lining=m["lining"], trim=m["metal"],
    length=1.55, width=2.05, folds=6))
ch.add("Head", "hood", hood(
    "ShadowHood", mat=m["cloth"], lining=m["lining"], trim=m["metal"],
    width=1.48, depth=1.62, height=1.55))
ch.add("Head", "hair", hair_premium(
    "ShadowHair", m["cloth"], style="swept", count=18,
    length=0.92, width=0.43, seed=29))
ch.build(OUT, atlas=2048, samples=32)
