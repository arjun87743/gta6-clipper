"""Settings for one streamer's clips: channel.yaml <- sources/<id>.yaml <- campaigns/<c>.yaml (if active).

  from pipeline import config
  cfg = config.load("asianjeff")    # merged dict, same keys the pipeline always used
  config.sources()                  # ids of enabled streamers

Dicts merge key by key; anything else (lists, strings) in a later file replaces the earlier value.
A campaign never changes the posting cadence (`autopost` is channel-wide).

If a source has no `layout:` block, the layout found automatically (pipeline/layout_auto.py) is read
from state/layouts/<id>.json.

Extra keys the pipeline adds:
  cfg["id"]           the source id (data folders and clip ids use it)
  cfg["campaign_id"]  id of the active campaign for this streamer, or None (a general clip)
  cfg["campaign_url"] that campaign's page, or None
"""
import copy
import json
from pathlib import Path

import yaml

from pipeline.tools import ROOT

CHANNEL = ROOT / "channel.yaml"
SOURCES = ROOT / "sources"
CAMPAIGNS = ROOT / "campaigns"


def _yaml(path):
    return yaml.safe_load(open(path)) or {}


def merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def sources(enabled_only=True):
    out = []
    for p in sorted(SOURCES.glob("*.yaml")):
        if p.name.startswith("_"):
            continue
        s = _yaml(p)
        if s.get("enabled", True) or not enabled_only:
            out.append(s.get("id", p.stem))
    return out


def active_campaign(source_id):
    """The active campaign for this streamer (first by file name), or None."""
    for p in sorted(CAMPAIGNS.glob("*.yaml")):
        c = _yaml(p)
        if c.get("active") and c.get("source") == source_id:
            return c
    return None


def stored_layout(source_id):
    from pipeline import state
    lay = state.load(f"layouts/{source_id}.json", None)
    return lay.get("layout") if lay and lay.get("ok") else None


def load(source_id, with_campaign=True):
    path = SOURCES / f"{source_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"no streamer settings: sources/{source_id}.yaml")
    src = _yaml(path)
    cfg = merge(_yaml(CHANNEL), {k: v for k, v in src.items() if k not in ("enabled",)})
    if not cfg.get("layout"):
        lay = stored_layout(source_id)
        if lay:
            cfg["layout"] = lay
    camp = active_campaign(source_id) if with_campaign else None
    if camp:
        over = {k: v for k, v in camp.items() if k not in ("id", "source", "active", "autopost", "name")}
        cfg = merge(cfg, over)
        cfg["campaign_name"] = camp.get("name", camp["id"])
    cfg["id"] = source_id
    cfg["campaign_id"] = camp["id"] if camp else None
    cfg["campaign_url"] = camp.get("campaign_url") if camp else None
    cfg.setdefault("source", {}).setdefault("name", src.get("name", source_id))
    return cfg


def channel():
    return _yaml(CHANNEL)


if __name__ == "__main__":
    import sys
    for sid in (sys.argv[1:] or sources()):
        print(json.dumps(load(sid), indent=1, ensure_ascii=False, default=str))
