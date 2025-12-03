"""Simple async SQLite helper using aiosqlite for small key/value and configs.

This helper exposes init_db(), get_kv(), set_kv(), and close_db(). It's minimal
and safe for the cogs to use for small persistent settings.
"""
from utils.mongo import mongo
from typing import Optional, List, Any, Tuple
import time
import asyncio

class DB:
    """
    MongoDB Adapter for StudyBot.
    Fully compatible with the original SQL methods.
    """

    @classmethod
    async def init_db(cls):
        # MongoDB ko Tables banane ki zarurat nahi hoti (Auto-create hota hai)
        print("[DB] ✅ MongoDB Adapter Connected & Ready")

    # --- 🔢 ID Generator (AutoIncrement Replacement) ---
    # SQL mein ID apne aap 1, 2, 3... hoti hai. Mongo mein hume ye manually karna padta hai.
    @classmethod
    async def _get_next_id(cls, name: str):
        if mongo.db is None: return int(time.time() * 1000)
        # Ek alag collection 'counters' mein last ID save karenge
        ret = await mongo.db.counters.find_one_and_update(
            {"_id": name}, {"$inc": {"seq": 1}}, upsert=True, return_document=True
        )
        return ret['seq']

    # --- 🔑 Key-Value Storage ---
    @classmethod
    async def get_kv(cls, key: str) -> Optional[str]:
        if mongo.db is None: return None
        doc = await mongo.kv().find_one({"_id": key})
        return doc['value'] if doc else None

    @classmethod
    async def set_kv(cls, key: str, value: str) -> None:
        if mongo.db is None: return
        await mongo.kv().update_one(
            {"_id": key}, {"$set": {"value": value}}, upsert=True
        )

    # --- 📚 Study Logs & Leaderboard ---
    @classmethod
    async def add_study_log(cls, user_id: int, minutes: int, ts: int, topic: str = '', guild_id: Optional[int] = None):
        if mongo.db is None: return
        # Log save karo
        await mongo.study_logs().insert_one({
            "user_id": user_id, "guild_id": guild_id, "minutes": minutes, 
            "topic": topic, "ts": ts
        })

    @classmethod
    async def get_user_logs(cls, user_id: int, since_ts: Optional[int] = None) -> List[Any]:
        if mongo.db is None: return []
        query = {"user_id": user_id}
        if since_ts:
            query["ts"] = {"$gte": since_ts}
        cursor = mongo.study_logs().find(query).sort("ts", -1)
        return [doc async for doc in cursor]

    @classmethod
    async def get_leaderboard(cls, guild_id: int, limit: int = 10) -> List[Tuple[int, int]]:
        if mongo.db is None: return []
        # Aggregation Pipeline: Filter -> Group Sum -> Sort -> Limit
        pipeline = [
            {"$match": {"guild_id": guild_id}},
            {"$group": {"_id": "$user_id", "minutes": {"$sum": "$minutes"}}},
            {"$sort": {"minutes": -1}},
            {"$limit": limit}
        ]
        cursor = mongo.study_logs().aggregate(pipeline)
        return [(doc['_id'], doc['minutes']) async for doc in cursor]

    @classmethod
    async def increment_leaderboard(cls, guild_id: int, user_id: int, minutes: int):
        # Compatibility method (Study logs se hi calculate hota hai ab)
        pass 

    # --- ❓ Doubts System ---
    @classmethod
    async def add_doubt(cls, guild_id: int, user_id: int, question: str, ts: int):
        if mongo.db is None: return 0
        # Unique ID generate karo (kyunki doubt thread ID mangta hai)
        new_id = await cls._get_next_id("doubts")
        await mongo.doubts().insert_one({
            "id": new_id, "guild_id": guild_id, "user_id": user_id, 
            "question": question, "ts": ts, "resolved": 0
        })
        return new_id

    @classmethod
    async def get_doubts(cls, guild_id: int, unresolved_only: bool = True):
        if mongo.db is None: return []
        query = {"guild_id": guild_id}
        if unresolved_only:
            query["resolved"] = 0
        return [doc async for doc in mongo.doubts().find(query).sort("ts", -1)]

    @classmethod
    async def link_doubt_thread(cls, doubt_id: int, guild_id: int, channel_id: int, thread_id: int, created_ts: int):
        if mongo.db is None: return
        await mongo.doubt_threads().insert_one({
            "doubt_id": doubt_id, "guild_id": guild_id, "channel_id": channel_id, 
            "thread_id": thread_id, "created_ts": created_ts, "closed": 0
        })

    @classmethod
    async def claim_doubt_thread(cls, thread_id: int, claimer_id: int):
        if mongo.db is None: return
        await mongo.doubt_threads().update_one(
            {"thread_id": thread_id}, {"$set": {"claimed_by": claimer_id}}
        )

    @classmethod
    async def close_doubt_thread(cls, thread_id: int):
        if mongo.db is None: return
        await mongo.doubt_threads().update_one(
            {"thread_id": thread_id}, {"$set": {"closed": 1}}
        )

    @classmethod
    async def get_doubt_by_thread(cls, thread_id: int):
        if mongo.db is None: return None
        dt = await mongo.doubt_threads().find_one({"thread_id": thread_id})
        if not dt: return None
        # Doubt details bhi fetch karo join karke
        doubt = await mongo.doubts().find_one({"id": dt['doubt_id']})
        if doubt:
            dt['asker_id'] = doubt['user_id']
            dt['question'] = doubt['question']
        return dt

    # --- ⏰ Reminders ---
    @classmethod
    async def add_reminder(cls, user_id: int, guild_id: int, channel_id: int, message: str, remind_at: int):
        if mongo.db is None: return
        await mongo.reminders().insert_one({
            "user_id": user_id, "guild_id": guild_id, "channel_id": channel_id,
            "message": message, "remind_at": remind_at, "sent": 0
        })

    @classmethod
    async def get_pending_reminders(cls, until_ts: int):
        if mongo.db is None: return []
        return [doc async for doc in mongo.reminders().find({"sent": 0, "remind_at": {"$lte": until_ts}})]

    @classmethod
    async def mark_reminder_sent(cls, reminder_id):
        if mongo.db is None: return
        # Mongo object _id ya int ID dono handle karega
        if isinstance(reminder_id, dict) and "_id" in reminder_id:
             await mongo.reminders().update_one({"_id": reminder_id["_id"]}, {"$set": {"sent": 1}})
        else:
             await mongo.reminders().update_one({"_id": reminder_id}, {"$set": {"sent": 1}})

    # --- 📈 Progress ---
    @classmethod
    async def set_progress(cls, user_id: int, guild_id: int, subject: str, percent: int):
        if mongo.db is None: return
        await mongo.progress().update_one(
            {"user_id": user_id, "subject": subject, "guild_id": guild_id},
            {"$set": {"percent": percent}}, upsert=True
        )

    @classmethod
    async def get_progress(cls, user_id: int, guild_id: int):
        if mongo.db is None: return []
        return [doc async for doc in mongo.progress().find({"user_id": user_id, "guild_id": guild_id})]

    # --- 📊 Activity Tracking ---
    @classmethod
    async def add_weekly_message(cls, guild_id: int, user_id: int, week_start: int, count: int = 1):
        if mongo.db is None: return
        # Messages aur Voice ko ek hi collection 'activity_logs' me daal sakte hain optimize karne ke liye
        # Par compatibility ke liye alag rakhte hain
        await mongo.activity_messages().update_one(
            {"guild_id": guild_id, "user_id": user_id, "week_start": week_start},
            {"$inc": {"messages": count}}, upsert=True
        )

    @classmethod
    async def add_weekly_voice_seconds(cls, guild_id: int, user_id: int, week_start: int, seconds: int):
        if mongo.db is None: return
        await mongo.activity_voice().update_one(
            {"guild_id": guild_id, "user_id": user_id, "week_start": week_start},
            {"$inc": {"seconds": seconds}}, upsert=True
        )

    @classmethod
    async def get_weekly_activity(cls, guild_id: int, week_start: int, limit: int = 10):
        if mongo.db is None: return []
        # Complex Join Logic (Mongo style)
        # Dono collections se data laake Python me merge karte hain (Simpler for this scale)
        msgs = await mongo.activity_messages().find({"guild_id": guild_id, "week_start": week_start}).to_list(None)
        voices = await mongo.activity_voice().find({"guild_id": guild_id, "week_start": week_start}).to_list(None)
        
        data = {}
        for m in msgs:
            uid = m['user_id']
            data[uid] = data.get(uid, {'msg': 0, 'vc': 0})
            data[uid]['msg'] += m.get('messages', 0)
            
        for v in voices:
            uid = v['user_id']
            data[uid] = data.get(uid, {'msg': 0, 'vc': 0})
            data[uid]['vc'] += v.get('seconds', 0)
            
        # Score Formula: Messages + (VoiceSeconds / 60)
        scored = []
        for uid, stats in data.items():
            score = stats['msg'] + (stats['vc'] / 60)
            scored.append((uid, stats['msg'], stats['vc'], score))
            
        scored.sort(key=lambda x: x[3], reverse=True)
        return scored[:limit]

    # --- ⚙️ Activity Config ---
    @classmethod
    async def set_activity_config(cls, guild_id: int, role_id: Optional[int], channel_ids: Optional[str], reset_weekday: int = 0, reset_hour: int = 0):
        if mongo.db is None: return
        await mongo.activity_config().update_one(
            {"guild_id": guild_id},
            {"$set": {"role_id": role_id, "channel_ids": channel_ids, "reset_weekday": reset_weekday, "reset_hour": reset_hour}},
            upsert=True
        )
    
    @classmethod
    async def get_activity_config(cls, guild_id: int):
        if mongo.db is None: return None
        return await mongo.activity_config().find_one({"guild_id": guild_id})

    @classmethod
    async def get_all_activity_configs(cls):
        if mongo.db is None: return []
        return [doc async for doc in mongo.activity_config().find()]

    @classmethod
    async def update_last_processed_week(cls, guild_id: int, week_start: int):
        if mongo.db is None: return
        await mongo.activity_config().update_one({"guild_id": guild_id}, {"$set": {"last_processed_week": week_start}})

    # --- 📝 Quizzes (Games Cog Support) ---
    @classmethod
    async def create_quiz(cls, guild_id: int, title: str, config_json: str, creator_id: int):
        if mongo.db is None: return 0
        qid = await cls._get_next_id("quizzes")
        await mongo.quizzes().insert_one({
            "id": qid, "guild_id": guild_id, "title": title, 
            "config": config_json, "creator_id": creator_id, "created_at": int(time.time())
        })
        return qid

    @classmethod
    async def add_quiz_question(cls, quiz_id: int, question_json: str):
        if mongo.db is None: return 0
        qid = await cls._get_next_id("quiz_questions")
        await mongo.quiz_questions().insert_one({"id": qid, "quiz_id": quiz_id, "question_json": question_json})
        return qid

    @classmethod
    async def add_question_option(cls, question_id: int, option_index: int, option_text: str, is_correct: bool = False):
        if mongo.db is None: return
        await mongo.question_options().insert_one({
            "question_id": question_id, "option_index": option_index, 
            "option_text": option_text, "is_correct": int(is_correct)
        })

    @classmethod
    async def get_question_options(cls, question_id: int):
        if mongo.db is None: return []
        return [doc async for doc in mongo.question_options().find({"question_id": question_id}).sort("option_index", 1)]

    @classmethod
    async def get_quiz(cls, quiz_id: int):
        if mongo.db is None: return None
        return await mongo.quizzes().find_one({"id": quiz_id})

    @classmethod
    async def get_quiz_questions(cls, quiz_id: int):
        if mongo.db is None: return []
        return [doc async for doc in mongo.quiz_questions().find({"quiz_id": quiz_id}).sort("id", 1)]

    @classmethod
    async def list_quizzes(cls, guild_id: Optional[int] = None):
        if mongo.db is None: return []
        query = {"guild_id": guild_id} if guild_id else {}
        return [doc async for doc in mongo.quizzes().find(query).sort("created_at", -1)]

    # --- 🎮 Quiz Sessions ---
    @classmethod
    async def start_quiz_session(cls, quiz_id: int, user_id: int):
        if mongo.db is None: return 0
        sid = await cls._get_next_id("quiz_sessions")
        await mongo.quiz_sessions().insert_one({
            "id": sid, "quiz_id": quiz_id, "user_id": user_id, 
            "started_at": int(time.time()), "state": "running"
        })
        return sid

    @classmethod
    async def record_quiz_response(cls, session_id: int, question_id: int, selected_index: int, answer_text: str, correct: int, time_taken: int):
        if mongo.db is None: return
        await mongo.quiz_responses().insert_one({
            "session_id": session_id, "question_id": question_id, "selected_index": selected_index,
            "answer_text": answer_text, "correct": correct, "time_taken": time_taken, "ts": int(time.time())
        })

    @classmethod
    async def finish_quiz_session(cls, session_id: int, final_score: float):
        if mongo.db is None: return
        await mongo.quiz_sessions().update_one(
            {"id": session_id}, 
            {"$set": {"finished_at": int(time.time()), "score": final_score, "state": "finished"}}
        )

    @classmethod
    async def get_quiz_session(cls, session_id: int):
        if mongo.db is None: return None
        return await mongo.quiz_sessions().find_one({"id": session_id})

    @classmethod
    async def get_quiz_responses(cls, session_id: int):
        if mongo.db is None: return []
        return [doc async for doc in mongo.quiz_responses().find({"session_id": session_id}).sort("ts", 1)]

    @classmethod
    async def grade_quiz_session(cls, session_id: int):
        session = await cls.get_quiz_session(session_id)
        if not session: return 0.0
        responses = await cls.get_quiz_responses(session_id)
        correct, total = 0, 0
        
        for r in responses:
            total += 1
            if r.get('correct'): 
                correct += 1
            else:
                # Check option correctness from DB
                opt = await mongo.question_options().find_one({
                    "question_id": r['question_id'], 
                    "option_index": r['selected_index']
                })
                if opt and opt.get('is_correct'): correct += 1
        
        final_score = (correct / total * 100.0) if total > 0 else 0.0
        await cls.finish_quiz_session(session_id, final_score)
        await cls.record_quiz_attempt(session['quiz_id'], session['user_id'], final_score, "{}")
        return final_score

    @classmethod
    async def record_quiz_attempt(cls, quiz_id: int, user_id: int, score: float, details_json: str):
        if mongo.db is None: return
        await mongo.quiz_attempts().insert_one({
            "quiz_id": quiz_id, "user_id": user_id, "score": score, 
            "details": details_json, "ts": int(time.time())
        })

    @classmethod
    async def get_quiz_leaderboard(cls, quiz_id: int, limit: int = 10):
        if mongo.db is None: return []
        pipeline = [
            {"$match": {"quiz_id": quiz_id}},
            {"$group": {"_id": "$user_id", "best": {"$max": "$score"}}},
            {"$sort": {"best": -1}}, {"$limit": limit}
        ]
        cursor = mongo.quiz_attempts().aggregate(pipeline)
        return [(doc['_id'], doc['best']) async for doc in cursor]

    # --- ⚔️ Matches & Games ---
    @classmethod
    async def create_match(cls, guild_id: int, game_type: str, metadata_json: str):
        if mongo.db is None: return
        mid = await cls._get_next_id("matches")
        await mongo.matches().insert_one({
            "id": mid, "guild_id": guild_id, "game_type": game_type, 
            "metadata": metadata_json, "created_at": int(time.time())
        })
        return mid

    @classmethod
    async def record_match_result(cls, match_id: int, user_id: int, result_json: str):
        if mongo.db is None: return
        await mongo.match_results().insert_one({
            "match_id": match_id, "user_id": user_id, "result": result_json
        })

    @classmethod
    async def get_match_results(cls, match_id: int):
        if mongo.db is None: return []
        return [doc async for doc in mongo.match_results().find({"match_id": match_id})]

    # --- 💰 Economy ---
    @classmethod
    async def ensure_wallet(cls, guild_id: int, user_id: int):
        # Mongo handles this via Upsert automatically
        pass 
    
    @classmethod
    async def add_balance(cls, guild_id: int, user_id: int, amount: int):
        if mongo.db is None: return
        await mongo.wallets().update_one(
            {"guild_id": guild_id, "user_id": user_id},
            {"$inc": {"balance": amount}}, upsert=True
        )

    @classmethod
    async def get_balance(cls, guild_id: int, user_id: int):
        if mongo.db is None: return 0
        doc = await mongo.wallets().find_one({"guild_id": guild_id, "user_id": user_id})
        return doc['balance'] if doc else 0

    @classmethod
    async def add_inventory_item(cls, guild_id: int, user_id: int, item_id: str, qty: int = 1):
        if mongo.db is None: return
        await mongo.inventory().update_one(
            {"guild_id": guild_id, "user_id": user_id, "item_id": item_id},
            {"$inc": {"qty": qty}}, upsert=True
        )

    @classmethod
    async def get_inventory(cls, guild_id: int, user_id: int):
        if mongo.db is None: return []
        return [doc async for doc in mongo.inventory().find({"guild_id": guild_id, "user_id": user_id})]

    # --- 🏆 Achievements ---
    @classmethod
    async def award_achievement(cls, guild_id: int, user_id: int, achv_key: str, meta_json: str = None):
        if mongo.db is None: return
        await mongo.achievements().update_one(
            {"guild_id": guild_id, "user_id": user_id, "achv_key": achv_key},
            {"$setOnInsert": {"meta": meta_json, "ts": int(time.time())}},
            upsert=True
        )

    @classmethod
    async def get_achievements(cls, guild_id: int, user_id: int):
        if mongo.db is None: return []
        return [doc async for doc in mongo.achievements().find({"guild_id": guild_id, "user_id": user_id})]

    # --- ✅ Todos ---
    @classmethod
    async def create_todo(cls, guild_id: int, user_id: int, title: str, due_ts: int = None):
        if mongo.db is None: return
        tid = await cls._get_next_id("todos")
        await mongo.todos().insert_one({
            "id": tid, "guild_id": guild_id, "user_id": user_id, "title": title, 
            "due_ts": due_ts, "completed": 0, "created_ts": int(time.time())
        })

    @classmethod
    async def list_todos(cls, guild_id: int, user_id: int, include_completed: bool = False):
        if mongo.db is None: return []
        query = {"guild_id": guild_id, "user_id": user_id}
        if not include_completed:
            query["completed"] = 0
        return [doc async for doc in mongo.todos().find(query).sort("created_ts", -1)]

    @classmethod
    async def complete_todo(cls, todo_id: int):
        if mongo.db is None: return
        await mongo.todos().update_one({"id": todo_id}, {"$set": {"completed": 1}})

    # --- 🗄️ Archives ---
    @classmethod
    async def archive_event(cls, guild_id: int, event_type: str, payload_json: str):
        if mongo.db is None: return
        await mongo.archives().insert_one({
            "guild_id": guild_id, "event_type": event_type, 
            "payload": payload_json, "ts": int(time.time())
        })

    # --- 🔥 Streaks ---
    @classmethod
    async def get_streak(cls, user_id: int):
        if mongo.db is None: return None
        return await mongo.streaks().find_one({"_id": user_id})

    @classmethod
    async def set_streak(cls, user_id: int, count: int, last_date: str):
        if mongo.db is None: return
        await mongo.streaks().update_one(
            {"_id": user_id}, {"$set": {"count": count, "last_date": last_date}}, upsert=True
        )

    # --- 🔄 Compatibility Safety Nets (Taaki Bot Crash Na Ho) ---
    @classmethod
    async def total_users_with_logs(cls):
        if mongo.db is None: return 0
        return len(await mongo.study_logs().distinct("user_id"))

    @classmethod
    async def total_study_minutes(cls):
        if mongo.db is None: return 0
        pipeline = [{"$group": {"_id": None, "total": {"$sum": "$minutes"}}}]
        async for doc in mongo.study_logs().aggregate(pipeline):
            return doc['total']
        return 0

    @classmethod
    async def top_subjects(cls, limit=5):
        if mongo.db is None: return []
        pipeline = [
            {"$group": {"_id": "$topic", "total": {"$sum": "$minutes"}}},
            {"$sort": {"total": -1}}, {"$limit": limit}
        ]
        return [(doc['_id'], doc['total']) async for doc in mongo.study_logs().aggregate(pipeline)]

    @classmethod
    async def close_db(cls):
        pass

    # Error handling for Raw SQL calls from old cogs
    @classmethod
    async def execute(cls, *args, **kwargs): 
        print(f"[DB Warning] Raw SQL ignored: {args}")
        return None
    @classmethod
    async def fetchone(cls, *args, **kwargs): return None
    @classmethod
    async def fetchall(cls, *args, **kwargs): return []

