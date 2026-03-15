"""G1 UFB robot with a pantry in a Viser viewer.

Spawns a Unitree G1 (UFB) robot and a pantry on a flat plane.
Loads the demo standing-balance checkpoint from /tmp/mjlab_cache/demo_ckpt.pt.
The Viser UI includes a slider to open/close the pantry door.

Run with:
  uv run python scripts/demos/g1_ufb_pantry.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing_extensions import override

import torch

import mjlab
import tyro
from mjlab.envs import ManagerBasedRlEnv
from mjlab.envs.mdp import reset_root_state_uniform
from mjlab.managers.event_manager import EventTermCfg
from mjlab.managers.scene_entity_config import SceneEntityCfg
from mjlab.rl import RslRlVecEnvWrapper
from mjlab.tasks.velocity.config.g1.env_cfgs import unitree_g1_rough_env_cfg
from mjlab.utils.torch import configure_torch_backends
from mjlab.viewer import ViserPlayViewer

# Make the repo root importable so `objects.pantry` resolves correctly.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from objects.pantry import get_pantry_cfg
from objects.food_items import (
    get_milk_cfg,
    get_eggs_cfg,
    get_butter_cfg,
    get_yogurt_cfg,
    get_lettuce_cfg,
    get_cheese_cfg,
    get_oj_cfg,
)


def load_actor_policy(ckpt_path: str, device: str):
    """Load just the actor MLP from a checkpoint, bypassing the runner.

    Reads the layer shapes directly from the state dict so nothing is
    hard-coded to a particular network size.
    """
    sd = torch.load(ckpt_path, map_location=device, weights_only=False)["model_state_dict"]

    # Observation normalizer statistics saved by the training run.
    mean = sd["actor_obs_normalizer._mean"].to(device)   # (1, obs_dim)
    std  = sd["actor_obs_normalizer._std"].to(device)    # (1, obs_dim)

    # Infer layer sizes from weight tensors and build the MLP.
    layer_weights = sorted(
        [(k, v) for k, v in sd.items() if k.startswith("actor.") and k.endswith(".weight")],
        key=lambda x: int(x[0].split(".")[1]),
    )
    layers: list[torch.nn.Module] = []
    for i, (_, w) in enumerate(layer_weights):
        out_features, in_features = w.shape
        layers.append(torch.nn.Linear(in_features, out_features))
        if i < len(layer_weights) - 1:
            layers.append(torch.nn.ELU())
    actor = torch.nn.Sequential(*layers).to(device)

    # Load actor weights.
    actor_sd = {k[len("actor."):]: v for k, v in sd.items() if k.startswith("actor.")}
    actor.load_state_dict(actor_sd)
    actor.eval()

    obs_dim = mean.shape[-1]

    class ActorPolicy:
        @torch.no_grad()
        def __call__(self, obs: torch.Tensor) -> torch.Tensor:
            # Env may return more dims than actor was trained on (e.g. critic
            # obs appended); take only the first obs_dim entries.
            obs_norm = (obs[:, :obs_dim] - mean) / (std + 1e-8)
            return actor(obs_norm)

    return ActorPolicy()


class PantryViserViewer(ViserPlayViewer):
    """ViserPlayViewer extended with a pantry door-hinge slider."""

    @override
    def setup(self) -> None:
        super().setup()

        # Resolve the pantry entity and its door_hinge joint index.
        self._pantry = self.env.unwrapped.scene["pantry"]
        joint_ids, _ = self._pantry.find_joints(("door_hinge",))
        self._door_joint_id = joint_ids[0]
        # Cached target angle — updated by the slider, applied every physics step.
        self._door_angle_rad: float = 0.0

        # Add a door-control folder below the main tab group.
        with self._server.gui.add_folder("Pantry Door"):
            self._door_slider = self._server.gui.add_slider(
                "Hinge angle (°)",
                min=-90,
                max=0,
                step=1,
                initial_value=0,
            )

        @self._door_slider.on_update
        def _(_) -> None:
            self._door_angle_rad = math.radians(self._door_slider.value)
            # Immediately write so the door responds even while paused.
            with self._sim_lock:
                self._write_door_angle()

    def _write_door_angle(self) -> None:
        """Push the cached door angle into the simulation joint."""
        pos = torch.tensor([[self._door_angle_rad]], device=self.env.device)
        vel = torch.zeros((1, 1), device=self.env.device)
        self._pantry.write_joint_position_to_sim(pos, joint_ids=[self._door_joint_id])
        self._pantry.write_joint_velocity_to_sim(vel, joint_ids=[self._door_joint_id])

    @override
    def sync_viewer_to_env(self) -> None:
        """Apply door angle before each physics step."""
        super().sync_viewer_to_env()
        self._write_door_angle()

    @override
    def step_simulation(self) -> None:
        """Apply door angle after each physics step to survive episode resets."""
        super().step_simulation()
        self._write_door_angle()


def main() -> None:
    configure_torch_backends()
    device = "cuda:0" if torch.cuda.is_available() else "cpu"

    # Use the rough env (160-dim obs, matching the checkpoint) but override
    # the terrain to a flat plane so the pantry sits on level ground.
    cfg = unitree_g1_rough_env_cfg(play=True)
    assert cfg.scene.terrain is not None
    cfg.scene.terrain.terrain_type = "plane"
    cfg.scene.terrain.terrain_generator = None

    cfg.sim.nconmax = 256  # pantry + food items inflate contact count

    # -- Add pantry 2 m in front of the robot origin -------------------------
    cfg.scene.entities["pantry"] = get_pantry_cfg(pos=(2.0, 0.0, 0.0))

    # -- Food items on pantry shelves ------------------------------------------
    # Pantry origin is at (2.0, 0.0, 0.0).  Shelf depth centre y_local=0.24.
    # 8 shelves, gap = 0.20 m.  Shelf i top z = 0.24 + i*0.22.
    # Place each item at z = shelf_top + item_half_height.
    PX = 2.0   # pantry x
    SY = 0.24  # shelf depth centre (world y, since pantry y=0)

    food_items = {
        "butter":  get_butter_cfg(pos=(PX - 0.15, SY, 0.24 + 0.025)),    # shelf 0
        "cheddar": get_cheese_cfg(pos=(PX + 0.20, SY, 0.46 + 0.025)),    # shelf 1
        "eggs":    get_eggs_cfg(pos=(PX,          SY, 0.68 + 0.035)),     # shelf 2
        "yogurt":  get_yogurt_cfg(pos=(PX - 0.20, SY, 0.90 + 0.05)),     # shelf 3
        "lettuce": get_lettuce_cfg(pos=(PX + 0.15, SY, 1.12 + 0.06)),    # shelf 4
        "milk":    get_milk_cfg(pos=(PX + 0.10,   SY, 1.56 + 0.10)),     # shelf 6
        "oj":      get_oj_cfg(pos=(PX - 0.10,     SY, 1.78 + 0.12)),     # shelf 7
    }
    cfg.scene.entities.update(food_items)

    # Fixed-base entities need a reset event so the mocap body is positioned.
    cfg.events["reset_pantry"] = EventTermCfg(
        func=reset_root_state_uniform,
        mode="reset",
        params={
            "asset_cfg": SceneEntityCfg("pantry"),
            "pose_range": {},   # no randomisation — keep the pantry at its init pos
        },
    )
    for name in food_items:
        cfg.events[f"reset_{name}"] = EventTermCfg(
            func=reset_root_state_uniform,
            mode="reset",
            params={
                "asset_cfg": SceneEntityCfg(name),
                "pose_range": {},
            },
        )

    env = ManagerBasedRlEnv(cfg=cfg, device=device)
    env = RslRlVecEnvWrapper(env)

    class ZeroPolicy:
        def __call__(self, obs) -> torch.Tensor:
            del obs
            return torch.zeros(env.unwrapped.action_space.shape, device=device)

    policy = ZeroPolicy()

    PantryViserViewer(env, policy).run()

    env.close()


if __name__ == "__main__":
    tyro.cli(main, config=mjlab.TYRO_FLAGS)
