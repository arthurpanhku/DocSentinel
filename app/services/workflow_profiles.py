"""Load and validate configurable AI SSDLC workflow profiles."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from app.core.config import settings
from app.models.ai_ssdlc import WorkflowProfile


class WorkflowProfileRegistry:
    def __init__(self, root: str | Path | None = None) -> None:
        self.root = Path(root or settings.AI_SSDLC_PROFILES_DIR).resolve()

    def list(self) -> tuple[WorkflowProfile, ...]:
        profiles: list[WorkflowProfile] = []
        if not self.root.exists():
            return ()
        for path in sorted(self.root.glob("*.yaml")):
            profiles.append(self._load_path(path))
        return tuple(profiles)

    def get(self, profile_id: str) -> WorkflowProfile:
        matches = [profile for profile in self.list() if profile.id == profile_id]
        if not matches:
            raise KeyError(profile_id)
        if len(matches) > 1:
            raise ValueError(f"Duplicate workflow profile id: {profile_id}")
        return matches[0]

    @staticmethod
    def _load_path(path: Path) -> WorkflowProfile:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"Workflow profile must be a mapping: {path}")
        profile = WorkflowProfile.model_validate(data)
        stage_ids = [stage.id for stage in profile.stages]
        if len(stage_ids) != len(set(stage_ids)):
            raise ValueError(f"Workflow profile has duplicate stage ids: {path}")
        return profile


@lru_cache(maxsize=1)
def get_workflow_profile_registry() -> WorkflowProfileRegistry:
    return WorkflowProfileRegistry()
