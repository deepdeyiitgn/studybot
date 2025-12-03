import json
import random

# --- DATA GENERATION UTILITIES ---

def generate_math_quiz():
    # Generates simple math questions for quiz
    a = random.randint(1, 100)
    b = random.randint(1, 100)
    op = random.choice(['+', '-', '*', '%'])
    
    if op == '+': ans = a + b
    elif op == '-': ans = a - b
    elif op == '*': ans = a * b
    elif op == '%': ans = a % b
    
    # Generate wrong options
    options = {ans}
    while len(options) < 4:
        options.add(ans + random.randint(-10, 10))
    
    choices = list(options)
    random.shuffle(choices)
    
    return {
        "q": f"What is {a} {op} {b}?",
        "choices": [str(c) for c in choices],
        "a": choices.index(ans) + 1  # 1-based index
    }

# Word banks for text generation
subjects = ["Physics", "Chemistry", "Maths", "Python", "AI", "JEE Mains"]
topics_phy = ["Rotational Motion", "Electrostatics", "Optics", "Thermodynamics", "Kinematics"]
topics_chem = ["Organic", "Inorganic", "Physical", "Bonding", "Solutions"]
topics_math = ["Calculus", "Vectors", "Probability", "Algebra", "Trigonometry"]
feelings = ["scared", "excited", "bored", "happy", "confused"]
actions = ["dance", "sing", "study", "code", "run", "jump"]

# Templates for Truths
truth_templates = [
    "What is your biggest fear regarding {subject}?",
    "Have you ever cheated in a {subject} test?",
    "Who is your favorite teacher in {subject} and why?",
    "What's the most embarrassing thing you did in school?",
    "If you could skip one subject forever, would it be {subject} or {subject}?",
    "How many hours did you actually study yesterday?",
    "What's a lie you told your parents about your marks?",
    "Do you have a crush on someone in your coaching?",
    "What is your dream IIT branch?",
    "If you don't clear JEE, what is your plan B?",
    "What's the longest you've gone without studying?",
    "Have you ever slept during a live class?",
    "What's your biggest distraction: Instagram or YouTube?",
    "Rate your preparation for {subject} on a scale of 1-10.",
    "Which topic in {subject} makes you cry?",
    "Have you ever ghosted a study partner?",
    "What's the weirdest dream you've had about exams?",
    "Who do you are jealous of in your class?",
    "What's a habit you want to change but can't?",
    "If you became the Education Minister, what would you change?"
]

# Templates for Dares
dare_templates = [
    "Do 20 pushups right now and send a video proof.",
    "Speak in English for the next 10 minutes without stopping.",
    "Send a voice note singing your favorite song.",
    "Change your discord nickname to 'I love {subject}' for 24 hours.",
    "Post a selfie with your {subject} book.",
    "Solve a {subject} question in 2 minutes and post the solution.",
    "Text your crush (or best friend) saying 'I am quitting JEE'.",
    "Don't touch your phone for the next 1 hour.",
    "Drink a full glass of water without stopping.",
    "Draw a diagram of {topic} and post it.",
    "Explain {topic} in a voice note like a teacher.",
    "Act like a monkey for 30 seconds on video.",
    "Send the last photo in your gallery.",
    "Write a 4-line poem about {subject}.",
    "Do a plank for 60 seconds.",
    "Message your mom 'I love you' and send screenshot.",
    "Reply to every message with 'Moye Moye' for 5 minutes.",
    "Balance a book on your head for 1 minute.",
    "Talk like a robot in the voice channel.",
    "Confess something embarrassing in the general chat."
]

# Word List
base_words = [
    "algorithm", "python", "java", "compiler", "variable", "function", "loop", "class", "object",
    "physics", "chemistry", "maths", "biology", "history", "english", "computer", "science",
    "reaction", "equation", "formula", "gravity", "force", "energy", "power", "work", "momentum",
    "galaxy", "universe", "planet", "star", "nebula", "blackhole", "asteroid", "comet", "orbit",
    "keyboard", "monitor", "mouse", "laptop", "screen", "internet", "wifi", "bluetooth", "server",
    "school", "college", "exam", "test", "result", "grade", "teacher", "student", "pencil", "pen",
    "friend", "enemy", "love", "hate", "happy", "sad", "angry", "excited", "tired", "bored",
    "apple", "banana", "orange", "grape", "mango", "pizza", "burger", "pasta", "rice", "curry",
    "cricket", "football", "tennis", "hockey", "chess", "ludo", "pubg", "minecraft", "valorant",
    "delhi", "mumbai", "kolkata", "chennai", "london", "paris", "tokyo", "newyork", "dubai",
    "dog", "cat", "bird", "fish", "lion", "tiger", "elephant", "monkey", "snake", "rabbit"
]

# --- GENERATION LOGIC ---

data = {
    "truths": [],
    "dares": [],
    "quiz": [],
    "words": []
}

# --- UPDATE: Reduced Counts Significantly ---
TRUTH_COUNT = 50
DARE_COUNT = 50
QUIZ_COUNT = 60
WORD_COUNT = 30

# Generate Truths
print(f"Generating {TRUTH_COUNT} Truths...")
while len(data["truths"]) < TRUTH_COUNT:
    t = random.choice(truth_templates)
    s1 = random.choice(subjects)
    s2 = random.choice(subjects)
    top = random.choice(topics_phy + topics_chem + topics_math)
    
    truth = t.format(subject=s1, topic=top)
    if "{subject}" in t and s1 == s2: 
        truth = t.replace("{subject}", s1, 1).replace("{subject}", "English") 
    
    if truth not in data["truths"]:
        data["truths"].append(truth)

# Generate Dares
print(f"Generating {DARE_COUNT} Dares...")
while len(data["dares"]) < DARE_COUNT:
    d = random.choice(dare_templates)
    s = random.choice(subjects)
    top = random.choice(topics_phy + topics_chem + topics_math)
    
    dare = d.format(subject=s, topic=top)
    if dare not in data["dares"]:
        data["dares"].append(dare)

# Generate Quiz Questions
print("Generating Quiz...")
# 1. Math Questions (Auto-generated)
for _ in range(20):
    data["quiz"].append(generate_math_quiz())

# 2. Tech/CS Questions (Static list, keep small selection or all)
cs_quiz = [
    {"q": "Who developed Python?", "choices": ["Guido van Rossum", "Elon Musk", "Bill Gates", "Mark Zuckerberg"], "a": 1},
    {"q": "What is the extension of Python files?", "choices": [".py", ".pt", ".pn", ".txt"], "a": 1},
    {"q": "Which is a mutable data type?", "choices": ["Tuple", "List", "String", "Integer"], "a": 2},
    {"q": "What does CPU stand for?", "choices": ["Central Process Unit", "Central Processing Unit", "Computer Personal Unit", "Central Processor Unit"], "a": 2},
    {"q": "What is 2**3 in Python?", "choices": ["6", "8", "9", "5"], "a": 2},
    {"q": "Which keyword is used for loops?", "choices": ["loop", "for", "repeat", "iterate"], "a": 2},
    {"q": "What is HTML used for?", "choices": ["Styling", "Structure", "Logic", "Database"], "a": 2},
    {"q": "RAM stands for?", "choices": ["Random Access Memory", "Read Access Memory", "Run Access Memory", "Real Access Memory"], "a": 1}
]
for q in cs_quiz:
    data["quiz"].append(q)

# 3. Simple GK/Science templates
elements = [("Hydrogen", 1), ("Helium", 2), ("Lithium", 3), ("Carbon", 6), ("Oxygen", 8), ("Sodium", 11), ("Iron", 26)]
quantities = [("Force", "Newton"), ("Energy", "Joule"), ("Power", "Watt"), ("Current", "Ampere"), ("Resistance", "Ohm")]

# Add just a few generated ones
for el, num in random.sample(elements, min(5, len(elements))):
    choices = [str(num), str(num+1), str(num+2), str(num-1) if num>1 else "0"]
    random.shuffle(choices)
    data["quiz"].append({
        "q": f"What is the atomic number of {el}?",
        "choices": choices,
        "a": choices.index(str(num)) + 1
    })

# Fill remaining quiz slots with Math generator
while len(data["quiz"]) < QUIZ_COUNT:
    data["quiz"].append(generate_math_quiz())

# Generate Words (Word Scramble)
print("Generating Words...")
prefixes = ["super", "anti", "non", "pre", "post", "re", "un"]
suffixes = ["ing", "tion", "er", "est", "ness", "less", "ful"]

# Add some base words
data["words"].extend(random.sample(base_words, min(10, len(base_words))))

while len(data["words"]) < WORD_COUNT:
    base = random.choice(base_words)
    if random.random() > 0.5:
        new_word = random.choice(prefixes) + base
    else:
        new_word = base + random.choice(suffixes)
    
    if len(new_word) > 4 and new_word not in data["words"]:
        data["words"].append(new_word)

# Save to file
print(f"Saving fresh batch to data/games_bank.json...")
print(f"Stats: Truths: {len(data['truths'])}, Dares: {len(data['dares'])}, Quiz: {len(data['quiz'])}, Words: {len(data['words'])}")

with open('data/games_bank.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)

print("Done! Lite Game bank created successfully.")
