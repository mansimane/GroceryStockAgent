"""Pantry entity: 1 m wide × 0.5 m deep × 2 m tall, 8 shelves, hinged door.

Coordinate system (pantry body origin = bottom-front-centre):

  x : −0.50 (left)  →  +0.50 (right)
  y :  0.00 (front, door side)  →  +0.50 (back wall)
  z :  0.00 (floor)  →  +2.00 (top)

The door is hinged at the left-front edge and swings outward (−y direction).
Joint "door_hinge": 0 rad = closed, −π/2 rad = fully open.
"""

from __future__ import annotations

import math

import mujoco

from mjlab.entity import EntityArticulationInfoCfg, EntityCfg

# ---------------------------------------------------------------------------
# Dimensions
# ---------------------------------------------------------------------------
W = 1.0    # exterior width  (x)
D = 0.5    # exterior depth  (y)
H = 2.0    # exterior height (z)
T = 0.02   # panel thickness

N_SHELVES = 8


# ---------------------------------------------------------------------------
# Spec builder
# ---------------------------------------------------------------------------

def get_pantry_spec() -> mujoco.MjSpec:
    """Return an MjSpec for the pantry (frame + shelves + passive door)."""
    spec = mujoco.MjSpec()
    spec.modelname = "pantry"

    # -- Materials -----------------------------------------------------------
    m_frame = spec.add_material()
    m_frame.name = "pantry_frame"
    m_frame.rgba[:] = (0.65, 0.42, 0.22, 1.0)   # walnut brown

    m_shelf = spec.add_material()
    m_shelf.name = "pantry_shelf"
    m_shelf.rgba[:] = (0.78, 0.57, 0.35, 1.0)   # lighter pine

    m_door = spec.add_material()
    m_door.name = "pantry_door"
    m_door.rgba[:] = (0.52, 0.33, 0.16, 1.0)    # darker oak

    m_handle = spec.add_material()
    m_handle.name = "pantry_handle"
    m_handle.rgba[:] = (0.80, 0.72, 0.20, 1.0)  # brass

    # -- Frame body ----------------------------------------------------------
    frame = spec.worldbody.add_body(name="pantry_frame")

    def add_box(parent, name: str, hs: tuple, pos: tuple, mat: str) -> None:
        """Add a box geom with half-extents *hs* and centre *pos*."""
        g = parent.add_geom()
        g.name = name
        g.type = mujoco.mjtGeom.mjGEOM_BOX
        g.size[:] = hs
        g.pos[:] = pos
        g.material = mat
        g.density = 700.0   # kg/m³  (solid wood)

    # -- Structural panels ---------------------------------------------------

    # Bottom floor (centre at z = T/2)
    add_box(frame, "bottom",
            (W / 2, D / 2, T / 2),
            (0.0, D / 2, T / 2),
            "pantry_frame")

    # Ceiling (centre at z = H − T/2)
    add_box(frame, "ceiling",
            (W / 2, D / 2, T / 2),
            (0.0, D / 2, H - T / 2),
            "pantry_frame")

    # Back wall (full width, interior height, centre y = D − T/2)
    add_box(frame, "back_wall",
            (W / 2, T / 2, (H - 2 * T) / 2),
            (0.0, D - T / 2, H / 2),
            "pantry_frame")

    # Left side wall (full depth, full height)
    add_box(frame, "left_wall",
            (T / 2, D / 2, H / 2),
            (-W / 2 + T / 2, D / 2, H / 2),
            "pantry_frame")

    # Right side wall
    add_box(frame, "right_wall",
            (T / 2, D / 2, H / 2),
            (W / 2 - T / 2, D / 2, H / 2),
            "pantry_frame")

    # -- 8 Shelves -----------------------------------------------------------
    # Interior vertical space: H − 2T = 1.96 m
    # 8 shelves (each T thick) + 9 equal gaps → gap = (1.96 − 8T) / 9 = 0.20 m
    interior_h = H - 2 * T
    gap = (interior_h - N_SHELVES * T) / (N_SHELVES + 1)   # 0.20 m

    # Shelf half-extents: fits inside side walls, runs back-wall to front opening
    shelf_hx = W / 2 - T          # 0.48 m
    shelf_hy = (D - T) / 2        # 0.24 m  (centre also at 0.24)
    shelf_hy_centre = shelf_hy

    for i in range(N_SHELVES):
        # Bottom of shelf i measured from pantry floor:
        #   T  (floor panel) + (i+1)*gap + i*T
        z_bottom = T + (i + 1) * gap + i * T
        z_centre = z_bottom + T / 2

        add_box(frame, f"shelf_{i:02d}",
                (shelf_hx, shelf_hy, T / 2),
                (0.0, shelf_hy_centre, z_centre),
                "pantry_shelf")

    # -- Door ----------------------------------------------------------------
    # Hinge at the left edge of the front opening, at mid-height.
    hinge_x = -(W / 2 - T)   # −0.48 m  (inner face of left wall)
    hinge_y = 0.0             #  0.00 m  (front face of pantry)
    hinge_z = H / 2           #  1.00 m  (mid-height)

    door_body = frame.add_body(name="pantry_door")
    door_body.pos[:] = (hinge_x, hinge_y, hinge_z)

    # Passive hinge joint — rotates around Z axis.
    # 0 rad = closed; −π/2 rad = fully open (swings outward in −y).
    door_joint = door_body.add_joint()
    door_joint.name = "door_hinge"
    door_joint.type = mujoco.mjtJoint.mjJNT_HINGE
    door_joint.axis[:] = (0.0, 0.0, 1.0)
    door_joint.range[:] = (-math.pi / 2, 0.0)
    door_joint.limited = mujoco.mjtLimited.mjLIMITED_TRUE
    door_joint.damping = 8.0    # N·m·s/rad — gentle friction so door doesn't flap

    # Door panel (centre offset from hinge along +x by half the door width)
    door_hw = W / 2 - T            # 0.48 m half-width
    door_hh = (H - 2 * T) / 2     # 0.98 m half-height
    add_box(door_body, "door_panel",
            (door_hw, T / 2, door_hh),
            (door_hw, 0.0, 0.0),   # centre at x = +0.48 from hinge, y = 0
            "pantry_door")

    # Door handle (near the free/right edge, on the outer face)
    add_box(door_body, "door_handle",
            (0.015, 0.025, 0.080),
            (2 * door_hw - 0.05, -(T / 2 + 0.025), 0.0),
            "pantry_handle")

    return spec


# ---------------------------------------------------------------------------
# Entity config (fixed-base articulated — passive door joint)
# ---------------------------------------------------------------------------

def get_pantry_cfg(pos: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> EntityCfg:
    """Return an EntityCfg for the pantry placed at *pos* (bottom-front-centre).

    Args:
        pos: (x, y, z) world position of the pantry's bottom-front-centre.
    """
    return EntityCfg(
        spec_fn=get_pantry_spec,
        init_state=EntityCfg.InitialStateCfg(
            pos=pos,
            joint_pos={"door_hinge": 0.0},   # start with door closed
        ),
        # Fixed-base articulated entity: door has a passive joint, no actuator.
        articulation=EntityArticulationInfoCfg(actuators=()),
    )
