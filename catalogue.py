"""Validated catalogue snapshots. Unknown metrics remain None."""
import hashlib
import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TASKS = ('knowledge', 'reasoning', 'code', 'summary', 'writing')
CRITERIA = ('quality', 'cost', 'emissions')


class Evidence(BaseModel):
    model_config = ConfigDict(extra='forbid')
    kind: Literal['synthetic', 'observed', 'estimated', 'unknown']
    reference: str | None = None


class LocalBinding(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)
    name: str = Field(min_length=1)
    digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    reference_output_tokens: int = Field(default=512, gt=0)


class Calibration(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)
    stage: Literal['P1_reference_pending_P2']
    quality_kind: Literal['AI_estimated']
    assumed_ac_watts: float = Field(gt=0)
    lifetime_active_hours: float = Field(gt=0)
    balanced_quality_weight: float = Field(default=.5, ge=0, le=1)


class ModelEntry(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    location: Literal['local', 'remote']
    quality: dict[str, float | None]
    eur_per_1k: float | None = Field(ge=0)
    g_per_1k: float | None = Field(ge=0)
    evidence: dict[str, Evidence]
    quality_samples: dict[str, int] = Field(default_factory=dict)
    local_binding: LocalBinding | None = None
    quality_intervals: dict[str, tuple[float, float]] = Field(default_factory=dict)

    @model_validator(mode='after')
    def metrics(self):
        if set(self.quality) != set(TASKS):
            raise ValueError('Quality must declare all five families, using null for unknowns.')
        if any(v is not None and not 0 <= v <= 1 for v in self.quality.values()):
            raise ValueError('Quality must be in [0, 1].')
        if set(self.evidence) != set(CRITERIA):
            raise ValueError('Evidence is required for each criterion.')
        if set(self.quality_samples) - set(TASKS) or any(n < 0 for n in self.quality_samples.values()):
            raise ValueError('Invalid quality sample sizes.')
        if self.local_binding is not None and self.location != 'local':
            raise ValueError('Local binding requires a local model.')
        if set(self.quality_intervals) - set(TASKS) or any(
            not 0 <= lo <= hi <= 1 for lo, hi in self.quality_intervals.values()
        ):
            raise ValueError('Invalid quality intervals.')
        return self


class Catalogue(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    version: str = Field(min_length=1)
    mode: Literal['demonstration', 'empirical']
    active_criteria: list[Literal['quality', 'cost', 'emissions']]
    models: list[ModelEntry] = Field(min_length=1)
    calibration: Calibration | None = None

    @model_validator(mode='after')
    def consistent(self):
        if not {'quality', 'cost'} <= set(self.active_criteria):
            raise ValueError('Quality and cost must be explicitly enabled.')
        if len(set(self.active_criteria)) != len(self.active_criteria):
            raise ValueError('Duplicate criteria.')
        if len({m.id for m in self.models}) != len(self.models):
            raise ValueError('Duplicate model identifiers.')
        if self.calibration is not None and (self.mode != 'empirical' or self.active_criteria != ['quality', 'cost']):
            raise ValueError('P1 reference calibration requires empirical quality and cost only.')
        for model in self.models:
            values = {'quality': any(v is not None for v in model.quality.values()),
                      'cost': model.eur_per_1k is not None, 'emissions': model.g_per_1k is not None}
            for key, present in values.items():
                evidence = model.evidence[key]
                if present and evidence.kind == 'unknown':
                    raise ValueError('A populated metric cannot have unknown evidence.')
                if self.mode == 'empirical' and present:
                    if evidence.kind == 'synthetic' or not evidence.reference or not evidence.reference.strip():
                        raise ValueError('Empirical values require a non-synthetic, referenced source.')
            if self.mode == 'empirical':
                if any(v is not None and model.quality_samples.get(task, 0) < 1 for task, v in model.quality.items()):
                    raise ValueError('Empirical quality requires sample sizes per family.')
        return self

    @property
    def digest(self):
        # Preserve historical receipts when the new optional fields are absent.
        excluded = {'models': {i: {k for k in ('local_binding', 'quality_intervals') if not getattr(m, k)}
                               for i, m in enumerate(self.models)}}
        if self.calibration is None:
            excluded['calibration'] = True
        return hashlib.sha256(self.model_dump_json(exclude=excluded).encode()).hexdigest()


def load_catalogue(path=None):
    path = Path(path or os.getenv('TFM_CATALOG_PATH') or Path(__file__).parent/'config/catalogue.demo.json')
    return Catalogue.model_validate(json.loads(path.read_text(encoding='utf-8')))


def effective_weights(weights, catalogue):
    if catalogue.calibration is not None and list(weights) == [.34, .33, .33]:
        q = catalogue.calibration.balanced_quality_weight
        return [q, 1-q, 0]
    values = [w if key in catalogue.active_criteria else 0 for key, w in zip(CRITERIA, weights)]
    total = sum(values)
    return [w / total for w in values]


CATALOGUE = load_catalogue()
