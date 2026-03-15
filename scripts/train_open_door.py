"""Train the G1 robot to stand upright and open the pantry door.

Checkpoints are saved to logs/open_pantry_door/.

Run with:
  uv run python scripts/train_open_door.py

Resume from a checkpoint:
  uv run python scripts/train_open_door.py --resume logs/open_pantry_door/<run>/model_<iter>.pt
"""

from __future__ import annotations

import datetime
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import mjlab
import torch
import tyro
from mjlab.envs import ManagerBasedRlEnv
from mjlab.rl import RslRlVecEnvWrapper
from mjlab.rl.runner import MjlabOnPolicyRunner
from mjlab.utils.torch import configure_torch_backends

# Make the repo root importable.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tasks.open_pantry_door.env_cfg import open_pantry_door_env_cfg
from tasks.open_pantry_door.rl_cfg import open_pantry_door_rl_cfg


@dataclass
class TrainCfg:
    resume: str | None = None
    """Path to a checkpoint .pt file to resume training from."""
    num_envs: int = 4096
    """Number of parallel environments."""


def main(train_cfg: TrainCfg) -> None:
    configure_torch_backends()
    device = "cuda:0" if torch.cuda.is_available() else "cpu"

    env_cfg = open_pantry_door_env_cfg(play=False)
    env_cfg.scene.num_envs = train_cfg.num_envs

    env = ManagerBasedRlEnv(cfg=env_cfg, device=device)
    agent_cfg = open_pantry_door_rl_cfg()
    env = RslRlVecEnvWrapper(env, clip_actions=agent_cfg.clip_actions)

    cfg_dict = asdict(agent_cfg)
    cfg_dict["logger"] = "tensorboard"  # no wandb auth needed; enables console output
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_dir = str(
        Path(__file__).resolve().parents[1] / "logs" / "open_pantry_door" / timestamp
    )
    runner = MjlabOnPolicyRunner(env, cfg_dict, log_dir=log_dir, device=device)

    if train_cfg.resume:
        runner.load(
            train_cfg.resume,
            load_cfg={"actor": True, "critic": True},
            strict=True,
            map_location=device,
        )

    try:
        runner.learn(
            num_learning_iterations=500,
            init_at_random_ep_len=True,
        )
    except KeyboardInterrupt:
        import os

        save_path = os.path.join(
            runner.logger.log_dir,
            f"model_{runner.current_learning_iteration}.pt",
        )
        runner.save(save_path)
        print(f"\n[interrupted] checkpoint saved to {save_path}")
    finally:
        env.close()


if __name__ == "__main__":
    tyro.cli(main, config=mjlab.TYRO_FLAGS)
