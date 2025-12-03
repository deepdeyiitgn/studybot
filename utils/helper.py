"""Utility helpers for studybot.

Functions:
 - async_load_json / async_save_json: lightweight async-friendly JSON persistence
 - parse_time: parse simple time strings like '10m', '2h', '1d', '30s'
"""
import json
import asyncio
from pathlib import Path
from typing import Any
from utils.mongo import mongo

async def async_load_json(path: Path, default: Any = None) -> Any:
    file_name = path.name
    
    # 1. Music/Cache ke liye Local Storage hi use karo
    if "music" in file_name.lower() or "cache" in file_name.lower():
        if not path.exists(): return default
        loop = asyncio.get_running_loop()
        try:
            data = await loop.run_in_executor(None, path.read_text, 'utf-8')
            return json.loads(data)
        except: return default

    # 2. Baaki files ke liye MongoDB try karo
    if mongo.db is not None:
        doc = await mongo.json_files().find_one({"_id": file_name})
        if doc: return doc.get("data", default)

    # 3. Fallback to Local
    if not path.exists(): return default
    loop = asyncio.get_running_loop()
    try:
        data = await loop.run_in_executor(None, path.read_text, 'utf-8')
        return json.loads(data)
    except: return default


async def async_save_json(path: Path, data: Any) -> None:
    file_name = path.name

    # 1. Music/Cache Local Save (Render)
    if "music" in file_name.lower() or "cache" in file_name.lower():
        path.parent.mkdir(parents=True, exist_ok=True)
        loop = asyncio.get_running_loop()
        text = json.dumps(data, ensure_ascii=False, indent=2)
        await loop.run_in_executor(None, path.write_text, text, 'utf-8')
        return

    # 2. Baaki sab MongoDB Save
    if mongo.db is not None:
        await mongo.json_files().update_one(
            {"_id": file_name},
            {"$set": {"data": data, "updated_at": asyncio.get_running_loop().time()}},
            upsert=True
        )
    else:
        # Fallback Local
        path.parent.mkdir(parents=True, exist_ok=True)
        loop = asyncio.get_running_loop()
        text = json.dumps(data, ensure_ascii=False, indent=2)
        await loop.run_in_executor(None, path.write_text, text, 'utf-8')

def parse_time(timestr: str) -> int:
    timestr = timestr.strip().lower()
    if timestr.isdigit(): return int(timestr)
    unit = timestr[-1]
    num = timestr[:-1]
    if not num.isdigit(): raise ValueError('Invalid time number')
    num = int(num)
    if unit == 's': return num
    if unit == 'm': return num * 60
    if unit == 'h': return num * 3600
    if unit == 'd': return num * 86400
    raise ValueError('Invalid time unit')
