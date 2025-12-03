import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URL = os.getenv("MONGODB_URI")

class MongoManager:
    def __init__(self):
        self.client = None
        self.db = None

    async def connect(self):
        if not self.client:
            print("[MONGO] 🍃 Connecting to MongoDB Atlas...")
            try:
                self.client = AsyncIOMotorClient(MONGO_URL)
                self.db = self.client.get_database("StudyBotDB")
                print("[MONGO] ✅ Connected successfully!")
            except Exception as e:
                print(f"[MONGO] ❌ Connection Failed: {e}")

    # Helpers
    def kv(self): return self.db.kv
    def study_logs(self): return self.db.study_logs
    def streaks(self): return self.db.streaks
    def doubts(self): return self.db.doubts
    def doubt_threads(self): return self.db.doubt_threads
    def reminders(self): return self.db.reminders
    def progress(self): return self.db.progress
    def quizzes(self): return self.db.quizzes
    def quiz_questions(self): return self.db.quiz_questions
    def question_options(self): return self.db.question_options
    def quiz_sessions(self): return self.db.quiz_sessions
    def quiz_responses(self): return self.db.quiz_responses
    def quiz_attempts(self): return self.db.quiz_attempts
    def matches(self): return self.db.matches
    def match_results(self): return self.db.match_results
    def wallets(self): return self.db.wallets
    def inventory(self): return self.db.inventory
    def achievements(self): return self.db.achievements
    def todos(self): return self.db.todos
    def archives(self): return self.db.archives
    def json_files(self): return self.db.json_files
    def activity_messages(self): return self.db.activity_messages
    def activity_voice(self): return self.db.activity_voice
    def activity_config(self): return self.db.activity_config

# Global Instance
mongo = MongoManager()
