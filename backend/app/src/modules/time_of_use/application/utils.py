from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Literal
from ..domain.value_objects import BandType, RangeBand, TimeRange


def now_taipei(dt: datetime | None = None) -> datetime:
    if dt is None:
        return datetime.now(ZoneInfo("Asia/Taipei"))
    # 確保是台北時區
    if dt.tzinfo is None:
        return dt.replace(tzinfo=ZoneInfo("Asia/Taipei"))
    return dt.astimezone(ZoneInfo("Asia/Taipei"))


def day_type_for(dt: datetime) -> Literal["weekday", "saturday", "sunday"]:
    # Monday=0 ... Sunday=6
    wd = dt.weekday()
    if wd <= 4:
        return "weekday"
    elif wd == 5:
        return "saturday"
    else:
        return "sunday"


def to_minutes(hhmm: str) -> int:
    """ "HH:MM" → 分鐘（00:00=0, 24:00=1440）"""
    if hhmm == "24:00":
        return 24 * 60
    hh, mm = map(int, hhmm.split(":"))
    if not (0 <= hh <= 24 and 0 <= mm < 60):
        raise ValueError(f"Invalid HH:MM: {hhmm}")
    return hh * 60 + mm


def expand_ranges(ranges_by_band: dict[BandType, list[TimeRange]]) -> list[RangeBand]:
    """將 {"peak":[{start,end}], "shoulder":[...], "offpeak":[...]} 轉成可比較的 RangeBand 清單"""
    out: list[RangeBand] = []
    for band, lst in ranges_by_band.items():
        for item in lst:
            start = _to_minutes(_normalize_time_str(item["start"]))
            end = _to_minutes(_normalize_time_str(item["end"]))
            if start == end:
                continue  # 零長度，忽略
            if start < end:
                out.append(RangeBand(start, end, band))
            else:
                # 跨午夜
                out.append(RangeBand(start, 1440, band))
                out.append(RangeBand(0, end, band))
    # 依開始時間排序（可選）
    out.sort(key=lambda r: (r.start_min, r.end_min))
    return out
