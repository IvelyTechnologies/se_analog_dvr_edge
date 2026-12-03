import json
import os
from pathlib import Path

DEFAULT_CONFIG_PATH = os.environ.get(
    "ANALOG_DVR_CONFIG",
    "/opt/ively/analog-dvr-edge/configs/dvr_channels.json",
)


def load_config(path: str | None = None) -> dict:
    config_path = Path(path or DEFAULT_CONFIG_PATH)
    with open(config_path, encoding="utf-8") as f:
        cfg = json.load(f)
    return validate_config(cfg)


def validate_config(cfg: dict) -> dict:
    """Validate a DVR configuration without reading or writing a file."""
    if not isinstance(cfg, dict):
        raise ValueError("configuration must be an object")
    if not cfg.get("site_prefix"):
        raise ValueError("site_prefix is required")
    dvr = cfg.get("dvr") or {}
    if not dvr.get("ip"):
        raise ValueError("dvr.ip is required")
    if not dvr.get("channels"):
        raise ValueError("dvr.channels is required")
    if not all(str(channel).strip().isdigit() and int(channel) > 0 for channel in dvr["channels"]):
        raise ValueError("dvr.channels must contain positive channel numbers")
    if not cfg.get("rtsp_candidates"):
        raise ValueError("rtsp_candidates is required")

    media_by_channel = cfg.get("media_by_channel")
    if media_by_channel is not None:
        if not isinstance(media_by_channel, dict):
            raise ValueError("media_by_channel must be an object keyed by configured channel")
        configured_channels = {int(channel) for channel in dvr["channels"]}
        for raw_channel, override in media_by_channel.items():
            try:
                channel = int(raw_channel)
            except (TypeError, ValueError) as exc:
                raise ValueError("media_by_channel keys must be channel numbers") from exc
            if channel not in configured_channels:
                raise ValueError(f"media_by_channel channel {channel} is not configured")
            if not isinstance(override, dict):
                raise ValueError(f"media_by_channel[{channel}] must be an object")
            video_mode = override.get("video_mode")
            if video_mode is not None and str(video_mode).strip().lower() not in {"copy", "transcode"}:
                raise ValueError(f"media_by_channel[{channel}].video_mode must be copy or transcode")
    mediamtx = cfg.get("mediamtx") or {}
    if "manage_hls" in mediamtx and not isinstance(mediamtx["manage_hls"], bool):
        raise ValueError("mediamtx.manage_hls must be true or false")
    if "hls_segment_count" in mediamtx:
        count = mediamtx["hls_segment_count"]
        if isinstance(count, bool) or not isinstance(count, int) or count < 2:
            raise ValueError("mediamtx.hls_segment_count must be an integer of at least 2")
    return cfg


def stream_name(site_prefix: str, channel: int) -> str:
    clean = str(site_prefix).strip().lower().replace(" ", "_")
    return f"{clean}_ch{int(channel)}_low"
