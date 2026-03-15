"""Training environment: G1 stands upright and opens the pantry door."""

from __future__ import annotations

import sys
from pathlib import Path

from mjlab.asset_zoo.robots.unitree_g1.g1_constants import HOME_KEYFRAME
from mjlab.envs.mdp import reset_root_state_uniform
from mjlab.managers.event_manager import EventTermCfg
from mjlab.managers.observation_manager import ObservationTermCfg
from mjlab.managers.reward_manager import RewardTermCfg
from mjlab.managers.scene_entity_config import SceneEntityCfg
from mjlab.tasks.velocity.config.g1.env_cfgs import unitree_g1_rough_env_cfg
from mjlab.tasks.velocity.mdp import UniformVelocityCommandCfg

# Make repo root importable.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from objects.pantry import get_pantry_cfg
from tasks.open_pantry_door import mdp

# Reward keys from the base velocity env that are irrelevant for a
# stand-and-reach task (locomotion-specific).
_LOCOMOTION_REWARDS_TO_REMOVE = (
    "track_linear_velocity",
    "track_angular_velocity",
    "angular_momentum",
    "air_time",
    "foot_clearance",
    "foot_swing_height",
    "foot_slip",
    "soft_landing",
)


def open_pantry_door_env_cfg(play: bool = False):
    """Return a ManagerBasedRlEnvCfg for the door-opening task.

    Builds on the rough-terrain G1 env (preserving the 160-dim actor obs
    for compatibility with the pretrained balance checkpoint) and adds:
      - A pantry entity placed 0.6 m ahead of the robot
      - A door-hinge-angle observation term  (+1 dim → 161 total)
      - A door_open reward (weight 10) — normalised [0, 1]
    """
    # Use rough env so height_scan is present (matches pretrained checkpoint).
    # Override terrain to a flat plane so the pantry sits on level ground.
    cfg = unitree_g1_rough_env_cfg(play=play)
    assert cfg.scene.terrain is not None
    cfg.scene.terrain.terrain_type = "plane"
    cfg.scene.terrain.terrain_generator = None

    cfg.sim.nconmax = 128  # pantry geoms inflate contact count

    # Terrain curriculum requires a terrain_generator; remove it since we use a flat plane.
    cfg.curriculum.pop("terrain_levels", None)

    # -- Robot: start upright ---------------------------------------------------
    cfg.scene.entities["robot"].init_state = HOME_KEYFRAME

    # -- Scene: pantry ----------------------------------------------------------
    # Place the pantry 0.6 m ahead so the robot can reach the door region
    # after a few steps without needing to walk far.
    cfg.scene.entities["pantry"] = get_pantry_cfg(pos=(0.6, 0.0, 0.0))

    cfg.events["reset_pantry"] = EventTermCfg(
        func=reset_root_state_uniform,
        mode="reset",
        params={
            "asset_cfg": SceneEntityCfg("pantry"),
            "pose_range": {},
        },
    )

    # -- Commands: hold position (zero velocity target) -------------------------
    twist_cmd = cfg.commands["twist"]
    assert isinstance(twist_cmd, UniformVelocityCommandCfg)
    twist_cmd.heading_command = False  # must be False when heading range is None
    twist_cmd.ranges = UniformVelocityCommandCfg.Ranges(
        lin_vel_x=(0.0, 0.0),
        lin_vel_y=(0.0, 0.0),
        ang_vel_z=(0.0, 0.0),
        heading=None,
    )

    # -- Observations: append door hinge angle ----------------------------------
    pantry_cfg = SceneEntityCfg("pantry")

    cfg.observations["actor"].terms["door_angle"] = ObservationTermCfg(
        func=mdp.door_hinge_angle,
        params={"pantry_cfg": pantry_cfg},
        scale=2.0 / 3.14159,  # map [−π/2, 0] → [−1, 0]
    )
    cfg.observations["critic"].terms["door_angle"] = ObservationTermCfg(
        func=mdp.door_hinge_angle,
        params={"pantry_cfg": pantry_cfg},
        scale=2.0 / 3.14159,
    )

    # -- Rewards ----------------------------------------------------------------
    # Drop locomotion-specific terms.
    for key in _LOCOMOTION_REWARDS_TO_REMOVE:
        cfg.rewards.pop(key, None)

    # Soften pose reward — strict posture would fight arm reaching.
    if "pose" in cfg.rewards:
        cfg.rewards["pose"].weight = 0.25

    # Primary objective: open the door.
    cfg.rewards["door_open"] = RewardTermCfg(
        func=mdp.door_open_reward,
        weight=10.0,
        params={"pantry_cfg": pantry_cfg},
    )

    # -- Episode length ---------------------------------------------------------
    if not play:
        cfg.episode_length_s = 20.0  # enough time to approach and push

    return cfg
