import json
import random

# Base templates for generating endless motivational variations
templates = [
    "Success in {subject} demands {action}.",
    "Every {time_unit} you waste is a {loss}.",
    "IIT-GN is waiting for {adjective} students who {action}.",
    "{subject} concepts are the building blocks of {goal}.",
    "Don't let {distraction} steal your {goal}.",
    "Your rank in {exam} depends on your {habit} today.",
    "Be a {noun}, not a {noun_bad}.",
    "{action} now, enjoy {reward} later.",
    "Pain of {habit} is better than pain of regret.",
    "Physics is about {concept}, not just memorizing formulas.",
    "Chemistry requires {concept} and {habit}.",
    "Maths is the language of {goal}, practice it daily.",
    "Deep, remember: {reminder}.",
    "Why settle for average when you can be {adjective}?",
    "Your parents are waiting for that {reward}.",
    "Prove them wrong with your {habit}.",
    "Sleep is for the weak, {habit} is for the strong.",
    "A 6-mark question in {subject} is an opportunity to show your {quality}.",
    "Consistency in {habit} beats intensity in {habit_bad}.",
    "Make your {time_unit} count towards {exam}.",
    "Revision of {subject} is the key to {goal}.",
    "Don't just watch videos, pick up the {noun} and solve.",
    "Your 11th class preparation is the foundation for {exam} 2027.",
    "Stay away from {distraction}, get closer to {goal}.",
    "Believe in the power of {habit}.",
    "You are writing your destiny with every {noun} you solve.",
    "Let your success make the noise, keep your {habit} silent.",
    "Turn your {emotion} into study fuel.",
    "Doubt kills more dreams than {distraction} ever will.",
    "Focus on the process, the {reward} will follow."
]

# Word banks to fill the templates
data = {
    "subject": ["Physics", "Chemistry", "Maths", "JEE Mains", "JEE Advanced", "Organic Chemistry", "Calculus", "Mechanics"],
    "action": ["relentless hard work", "consistent practice", "deep focus", "sacrificing sleep", "solving PYQs", "taking mock tests", "revising daily"],
    "time_unit": ["minute", "hour", "day", "second", "morning", "night", "weekend"],
    "loss": ["lost rank", "missed opportunity", "step back from IIT", "victory for your competitors"],
    "goal": ["IIT-GN", "AIR under 700", "JEE 2027 Success", "your dream life", "computer science engineering"],
    "adjective": ["relentless", "unstoppable", "focused", "disciplined", "extraordinary", "legendary", "visionary"],
    "distraction": ["Instagram", "laziness", "gaming", "negative thoughts", "fake motivation", "comfort zone", "procrastination"],
    "exam": ["JEE Mains", "JEE Advanced", "Class 11 Exams", "your future"],
    "habit": ["discipline", "consistency", "hard work", "smart work", "focus", "persistence", "grind"],
    "noun": ["pen", "notebook", "PYQ book", "NCERT", "mock test", "problem set"],
    "noun_bad": ["dreamer without action", "complainer", "average student", "procrastinator"],
    "habit_bad": ["short bursts of study", "watching reels", "daydreaming", "giving up"],
    "reward": ["IIT Bombay", "IIT-GN Campus", "success", "respect", "your parents' smile", "financial freedom"],
    "concept": ["logic", "visualization", "understanding", "clarity", "patience", "application"],
    "reminder": ["You are a fighter", "Jadoo is watching", "Time is ticking", "Goals don't wait", "You were born for this"],
    "quality": ["brilliance", "dedication", "mastery", "knowledge", "fighting spirit"],
    "emotion": ["anger", "sadness", "loneliness", "fear", "excitement"]
}

# Fixed manually written high-quality quotes
fixed_quotes = [
    "Mehnat itni shanti se karo ki tumhari safalta shor macha de.",
    "IIT-GN is not a dream, it is a commitment.",
    "Today's struggle is tomorrow's strength.",
    "JEE ki race lambi hai, rukna nahi hai.",
    "Don't measure your progress by pages, measure it by clarity.",
    "Ek PYQ solve karna, ek step aage badhna hai.",
    "Be a Warrior, not a Worrier.",
    "The best view comes after the hardest climb.",
    "Har subah 6 AM ki live stream, tumhari commitment ki nishani hai.",
    "Small daily improvements are the key to staggering long-term results.",
    "Stop waiting for inspiration; be your own motivational fire.",
    "Agar tumhare sapne bade hain, toh tumhari neend choti honi chahiye.",
    "Discipline is choosing between what you want now and what you want most.",
    "Your future self is thanking you for the work you are doing right now.",
    "Padhai ke time sirf padhai. Phone, distractions, sab side pe!",
    "Great things are built one small, focused study session at a time.",
    "Jitna zyada paseena practice mein bahoge, utna kam khoon exam mein niklega.",
    "Remember: You are Deep Dey, the hard-working JEE aspirant.",
    "One full syllabus revision is the goal. Don't settle for less.",
    "Every time you open your book, you are one step closer to your dream college."
]

# Generate unique quotes
generated_quotes = set(fixed_quotes)
# --- UPDATE: Reduced quantity significantly for speed ---
target_count = 50  # Pehle 800 tha, ab 50 hai. Instant load hoga!

while len(generated_quotes) < target_count:
    template = random.choice(templates)
    # Fill template with random choices from data
    try:
        quote = template.format(
            subject=random.choice(data["subject"]),
            action=random.choice(data["action"]),
            time_unit=random.choice(data["time_unit"]),
            loss=random.choice(data["loss"]),
            goal=random.choice(data["goal"]),
            adjective=random.choice(data["adjective"]),
            distraction=random.choice(data["distraction"]),
            exam=random.choice(data["exam"]),
            habit=random.choice(data["habit"]),
            noun=random.choice(data["noun"]),
            noun_bad=random.choice(data["noun_bad"]),
            habit_bad=random.choice(data["habit_bad"]),
            reward=random.choice(data["reward"]),
            concept=random.choice(data["concept"]),
            reminder=random.choice(data["reminder"]),
            quality=random.choice(data["quality"]),
            emotion=random.choice(data["emotion"])
        )
        generated_quotes.add(quote)
    except KeyError:
        continue 

# Convert to list and save to JSON
quotes_list = list(generated_quotes)
output_data = {"quotes": quotes_list}

with open('data/quotes.json', 'w') as f:
    json.dump(output_data, f, indent=4)

print(f"Successfully generated {len(quotes_list)} fresh quotes in data/quotes.json")
