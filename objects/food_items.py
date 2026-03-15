"""Low-resolution food items for pantry simulation.

Each item is a single rigid body built from simple MuJoCo primitives
(boxes, cylinders, ellipsoids).  All dimensions are in metres and
approximate the real-world object closely enough to look recognisable
in the viewer while staying cheap to simulate.

Every item exposes:
  get_<name>_spec()  -> mujoco.MjSpec
  get_<name>_cfg(pos) -> EntityCfg
"""

from __future__ import annotations

import mujoco

from mjlab.entity import EntityCfg


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _simple_body_spec(
    model_name: str,
    body_name: str,
    geom_name: str,
    geom_type: int,
    size: tuple,
    rgba: tuple[float, float, float, float],
    density: float = 500.0,
) -> mujoco.MjSpec:
    """Build an MjSpec containing a single body with one geom."""
    spec = mujoco.MjSpec()
    spec.modelname = model_name

    mat = spec.add_material()
    mat.name = f"{model_name}_mat"
    mat.rgba[:] = rgba

    body = spec.worldbody.add_body(name=body_name)
    g = body.add_geom()
    g.name = geom_name
    g.type = geom_type
    g.size[:] = size
    g.material = mat.name
    g.density = density
    return spec


def _food_cfg(
    spec_fn,
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> EntityCfg:
    return EntityCfg(
        spec_fn=spec_fn,
        init_state=EntityCfg.InitialStateCfg(pos=pos),
    )


# ---------------------------------------------------------------------------
# Milk carton  ~7 × 7 × 20 cm
# ---------------------------------------------------------------------------

def get_milk_spec() -> mujoco.MjSpec:
    return _simple_body_spec(
        model_name="milk",
        body_name="milk_body",
        geom_name="milk_box",
        geom_type=mujoco.mjtGeom.mjGEOM_BOX,
        size=(0.035, 0.035, 0.10),
        rgba=(0.95, 0.97, 1.0, 1.0),
        density=1030.0,
    )

def get_milk_cfg(pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> EntityCfg:
    return _food_cfg(get_milk_spec, pos)


# ---------------------------------------------------------------------------
# Egg carton  ~15 × 10 × 7 cm
# ---------------------------------------------------------------------------

def get_eggs_spec() -> mujoco.MjSpec:
    return _simple_body_spec(
        model_name="eggs",
        body_name="eggs_body",
        geom_name="eggs_box",
        geom_type=mujoco.mjtGeom.mjGEOM_BOX,
        size=(0.075, 0.05, 0.035),
        rgba=(0.85, 0.82, 0.75, 1.0),
        density=300.0,
    )

def get_eggs_cfg(pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> EntityCfg:
    return _food_cfg(get_eggs_spec, pos)


# ---------------------------------------------------------------------------
# Butter block  ~12 × 5 × 5 cm
# ---------------------------------------------------------------------------

def get_butter_spec() -> mujoco.MjSpec:
    return _simple_body_spec(
        model_name="butter",
        body_name="butter_body",
        geom_name="butter_box",
        geom_type=mujoco.mjtGeom.mjGEOM_BOX,
        size=(0.06, 0.025, 0.025),
        rgba=(1.0, 0.92, 0.50, 1.0),
        density=900.0,
    )

def get_butter_cfg(pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> EntityCfg:
    return _food_cfg(get_butter_spec, pos)


# ---------------------------------------------------------------------------
# Yogurt cup  radius ~3.5 cm, height ~10 cm
# ---------------------------------------------------------------------------

def get_yogurt_spec() -> mujoco.MjSpec:
    return _simple_body_spec(
        model_name="yogurt",
        body_name="yogurt_body",
        geom_name="yogurt_cup",
        geom_type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        size=(0.035, 0.05, 0.0),
        rgba=(0.95, 0.95, 0.98, 1.0),
        density=1050.0,
    )

def get_yogurt_cfg(pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> EntityCfg:
    return _food_cfg(get_yogurt_spec, pos)


# ---------------------------------------------------------------------------
# Lettuce head  roughly spherical, radius ~8 cm
# ---------------------------------------------------------------------------

def get_lettuce_spec() -> mujoco.MjSpec:
    return _simple_body_spec(
        model_name="lettuce",
        body_name="lettuce_body",
        geom_name="lettuce_ball",
        geom_type=mujoco.mjtGeom.mjGEOM_ELLIPSOID,
        size=(0.08, 0.08, 0.06),
        rgba=(0.40, 0.75, 0.30, 1.0),
        density=250.0,
    )

def get_lettuce_cfg(pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> EntityCfg:
    return _food_cfg(get_lettuce_spec, pos)


# ---------------------------------------------------------------------------
# Cheddar cheese block  ~10 × 6 × 5 cm
# ---------------------------------------------------------------------------

def get_cheese_spec() -> mujoco.MjSpec:
    return _simple_body_spec(
        model_name="cheddar",
        body_name="cheddar_body",
        geom_name="cheddar_block",
        geom_type=mujoco.mjtGeom.mjGEOM_BOX,
        size=(0.05, 0.03, 0.025),
        rgba=(1.0, 0.75, 0.20, 1.0),
        density=1100.0,
    )

def get_cheese_cfg(pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> EntityCfg:
    return _food_cfg(get_cheese_spec, pos)


# ---------------------------------------------------------------------------
# Orange juice carton  ~7 × 7 × 24 cm
# ---------------------------------------------------------------------------

def get_oj_spec() -> mujoco.MjSpec:
    return _simple_body_spec(
        model_name="orange_juice",
        body_name="oj_body",
        geom_name="oj_box",
        geom_type=mujoco.mjtGeom.mjGEOM_BOX,
        size=(0.035, 0.035, 0.12),
        rgba=(1.0, 0.60, 0.10, 1.0),
        density=1050.0,
    )

def get_oj_cfg(pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> EntityCfg:
    return _food_cfg(get_oj_spec, pos)
