"""Custom MDP terms for the pantry door-opening task."""

from __future__ import annotations

import math

import torch

from mjlab.envs import ManagerBasedRlEnv
from mjlab.managers.scene_entity_config import SceneEntityCfg

_PANTRY_CFG = SceneEntityCfg("pantry")


def door_hinge_angle(
    env: ManagerBasedRlEnv,
    pantry_cfg: SceneEntityCfg = _PANTRY_CFG,
) -> torch.Tensor:
    """Door hinge angle in radians.

    Shape: (num_envs, 1).  0 = closed, −π/2 = fully open.
    """
    pantry = env.scene[pantry_cfg.name]
    joint_ids, _ = pantry.find_joints(("door_hinge",))
    return pantry.data.joint_pos[:, joint_ids]  # (num_envs, 1)


def door_open_reward(
    env: ManagerBasedRlEnv,
    pantry_cfg: SceneEntityCfg = _PANTRY_CFG,
) -> torch.Tensor:
    """Reward in [0, 1] proportional to how far the door is open.

    0 = door fully closed, 1 = door fully open (−π/2 rad).
    """
    pantry = env.scene[pantry_cfg.name]
    joint_ids, _ = pantry.find_joints(("door_hinge",))
    angle = pantry.data.joint_pos[:, joint_ids[0]]  # (num_envs,)
    # angle ∈ [−π/2, 0] → reward ∈ [0, 1]
    return (-angle / (math.pi / 2)).clamp(0.0, 1.0)
