 python backend-ultimate.py

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
import base64
import random
import math
import json

app = FastAPI(title="CleanQuest Ultimate AI", version="5.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
#data model
class ChatMessage(BaseModel):
    message: str
    user_id: Optional[str] = None
    user_location: Optional[Dict[str, float]] = None

class User(BaseModel):
    id: str
    name: str
    points: int = 0
    badge: str = "Beginner"
    reports: int = 0
    streak: int = 0

# training 
WASTE_KNOWLEDGE = {
    "plastic": {
        "keywords": ["plastic", "bottle", "bag", "container", "pet", "hdpe", "pvc"],
        "disposal_tips": [
            "Rinse and dry all plastic before recycling",
            "Remove labels and caps from bottles",
            "Flatten bottles to save bin space",
            "Never mix plastic with other waste types",
            "Avoid putting oily or greasy plastic in recycling"
        ],
        "environmental_impact": "Plastic takes 450+ years to decompose. Recycling 1 plastic bottle saves enough energy to power a laptop for 3 hours.",
        "points": 50
    },
    "paper": {
        "keywords": ["paper", "cardboard", "newspaper", "magazine", "box"],
        "disposal_tips": [
            "Keep paper DRY - moisture ruins recyclability",
            "Flatten cardboard boxes",
            "Remove plastic windows from envelopes",
            "Staples and tape are acceptable",
            "Don't mix wet paper with dry paper"
        ],
        "environmental_impact": "Paper recycling saves 24 trees per ton!",
        "points": 40
    },
    "metal": {
        "keywords": ["metal", "aluminum", "can", "steel", "tin", "foil"],
        "disposal_tips": [
            "Rinse food residue from cans",
            "Crush aluminum cans to save space",
            "Steel and aluminum can be mixed",
            "Remove labels if possible",
            "Avoid mixing with plastic or paper"
        ],
        "environmental_impact": "Aluminum can be recycled infinitely! 1 can saves 3 hours of TV energy.",
        "points": 55
    },
    "glass": {
        "keywords": ["glass", "bottle", "jar", "wine", "beer"],
        "disposal_tips": [
            "Rinse glass before disposal",
            "Remove metal caps and lids",
            "Separate by color if program requires",
            "Wrap broken glass carefully",
            "Don't mix with ceramics or mirrors"
        ],
        "environmental_impact": "Glass takes 1000 years to decompose naturally.",
        "points": 45
    },
    "organic": {
        "keywords": ["organic", "food", "vegetable", "fruit", "garden", "waste", "compost", "peel"],
        "disposal_tips": [
            "Separate from all non-organic waste",
            "NO plastic bags with organic waste",
            "Mix dry and wet waste for composting",
            "NO meat/dairy for home composting",
            "Break down large items"
        ],
        "environmental_impact": "1 ton compost = 1200kg CO2 saved!",
        "points": 60
    },
    "e-waste": {
        "keywords": ["e-waste", "electronic", "phone", "laptop", "battery", "cable", "tv"],
        "disposal_tips": [
            "⚠️ NEVER put in regular trash!",
            "Take to designated e-waste centers",
            "Remove personal data before disposing",
            "Ask retailers for free recycling programs",
            "Never mix with regular waste"
        ],
        "environmental_impact": "1 ton e-waste = MORE gold than a gold mine!",
        "points": 100
    }
}

# badge system
BADGES = {
    "Beginner": {"min_points": 0, "emoji": "🌱", "description": "Just started your journey"},
    "Eco Warrior": {"min_points": 200, "emoji": "💪", "description": "200+ points"},
    "Green Hero": {"min_points": 500, "emoji": "🦸", "description": "500+ points"},
    "Planet Savior": {"min_points": 1000, "emoji": "🌍", "description": "1000+ points"},
    "Zero Waste Master": {"min_points": 2000, "emoji": "♻️", "description": "2000+ points"}
}

# In-memory databases
trash_bins_db = {}
vehicles_db = {}
users_db = {}
chat_history = {}
leaderboard = []

def init_data():
    global trash_bins_db, vehicles_db
    
    bins = [
        {"name": "T. Nagar Central Hub", "lat": 13.0427, "lng": 80.2340, "type": "recycling"},
        {"name": "Anna Nagar Park Terminal", "lat": 13.0878, "lng": 80.2085, "type": "recycling"},
        {"name": "Marina Beach North", "lat": 13.0569, "lng": 80.2825, "type": "regular"},
        {"name": "Adyar Organic", "lat": 13.0067, "lng": 80.2571, "type": "organic"},
        {"name": "Mylapore Center", "lat": 13.0339, "lng": 80.2619, "type": "regular"},
        {"name": "Velachery Eco-Hub", "lat": 13.0106, "lng": 80.2289, "type": "recycling"},
    ]
    
    for i, bin_data in enumerate(bins):
        bin_id = f"BIN_{i+1:03d}"
        trash_bins_db[bin_id] = {
            "id": bin_id,
            "name": bin_data["name"],
            "latitude": bin_data["lat"],
            "longitude": bin_data["lng"],
            "type": bin_data["type"],
            "status": "available",
            "capacity": random.randint(30, 95),
        }
    
    vehicles = [
        {"route": "T. Nagar → Mylapore", "lat": 13.0427, "lng": 80.2340, "driver": "Rajesh"},
        {"route": "Anna Nagar → Velachery", "lat": 13.0878, "lng": 80.2085, "driver": "Priya"},
        {"route": "Marina → Adyar", "lat": 13.0569, "lng": 80.2825, "driver": "Arjun"},
    ]
    
    for i, v in enumerate(vehicles):
        vid = f"VEH_{i+1:03d}"
        vehicles_db[vid] = {
            "id": vid,
            "latitude": v["lat"],
            "longitude": v["lng"],
            "route": v["route"],
            "driver_name": v["driver"],
            "status": "active",
            "capacity": random.randint(20, 95),
        }

init_data()

# Helper function
def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def get_user(user_id: str) -> User:
    if user_id not in users_db:
        users_db[user_id] = User(id=user_id, name=f"User_{user_id[:4]}", points=0, badge="Beginner", reports=0, streak=0)
    return users_db[user_id]

def update_badge(user: User):
    for badge_name, badge_info in sorted(BADGES.items(), key=lambda x: x[1]["min_points"], reverse=True):
        if user.points >= badge_info["min_points"]:
            user.badge = badge_name
            break

def add_points(user_id: str, points: int):
    user = get_user(user_id)
    user.points += points
    update_badge(user)
    user.reports += 1

def generate_human_ai_response(message: str, user_id: str, user_location: Optional[Dict] = None) -> str:
    """Generate responses that feel natural and human-like"""
    msg_lower = message.lower().strip()
    user = get_user(user_id)
    
    # Greetings
    greetings = {
        "hi": [
            f"Hey there! 👋 Welcome back! How's your waste management journey going?",
            f"Hi {user.name}! 😊 Great to see you. What can I help with today?",
            f"Yo! {user.name}! Ready to help the planet? 🌍",
            f"Hey {user.name}! What's up? Let's make a difference today! 💪"
        ],
        "hello": [
            f"Hey {user.name}! 👋 Always happy to help.",
            f"Hello! 😊 What waste questions do you have?",
            f"Hi there! How can I assist you today?"
        ],
        "hey": [
            f"Hey! {user.name}, what's on your mind?",
            f"Yo! What do you need help with?",
            f"Hey there! Ready to learn something cool? 🌱"
        ]
    }
    
    for greeting, responses in greetings.items():
        if greeting in msg_lower:
            return random.choice(responses)
    
    # Convo
    if "how are you" in msg_lower:
        responses = [
            f"I'm doing great! 🤖 How about you, {user.name}? Learning anything cool about waste?",
            "Functioning perfectly! 😄 Thanks for asking. Ready to tackle some waste?",
            "All good here! Just excited to help save the planet with you! 🌍"
        ]
        return random.choice(responses)
    
    if "what is your name" in msg_lower or "who are you" in msg_lower:
        return f"I'm CleanQuest AI! 🤖 Your eco-friendly assistant. Nice to meet you, {user.name}! 😊"
    
    # gamification and stats
    if any(word in msg_lower for word in ["points", "badge", "rank", "score", "leaderboard", "my stats"]):
        badge_emoji = BADGES[user.badge]["emoji"]
        return f"""🏆 Your Stats, {user.name}! 🏆

Points: {user.points} ⭐
Badge: {badge_emoji} {user.badge}
Reports: {user.reports} 📝
Streak: {user.streak} days 🔥

Great job! Keep it up! You're making a real difference! 🌟"""
    
    # Facts
    for waste_type, knowledge in WASTE_KNOWLEDGE.items():
        for keyword in knowledge["keywords"]:
            if keyword in msg_lower:
                tips_str = "\n".join([f"• {tip}" for tip in knowledge["disposal_tips"][:3]])
                response = f"""🔍 {waste_type.upper()} DISPOSAL GUIDE

{tips_str}

💡 Did you know? {knowledge['environmental_impact']}

You get {knowledge['points']} points for reporting this! 🎉"""
                return response
    
    # location
    if any(word in msg_lower for word in ["bin", "where", "near", "closest", "find"]):
        if user_location:
            lat = user_location.get("lat", 13.0827)
            lng = user_location.get("lng", 80.2707)
            
            nearby = []
            for bin_data in trash_bins_db.values():
                dist = calculate_distance(lat, lng, bin_data["latitude"], bin_data["longitude"])
                if dist <= 3.0:
                    nearby.append({**bin_data, "distance_km": round(dist, 2)})
            
            nearby.sort(key=lambda x: x["distance_km"])
            
            if nearby:
                response = f"📍 Hey {user.name}! Found {len(nearby)} bins near you:\n\n"
                for i, b in enumerate(nearby[:3], 1):
                    response += f"{i}. **{b['name']}** - {b['distance_km']}km away\n"
                    response += f"   Type: {b['type'].title()} | Capacity: {b['capacity']}%\n\n"
                response += "Go recycle and earn points! ♻️"
                return response
        return "📍 I'd love to help you find bins! Please enable location access so I can find the nearest ones. 😊"
    
    # vehical details 
    if any(word in msg_lower for word in ["vehicle", "truck", "collection", "when", "schedule"]):
        vehicles = list(vehicles_db.values())
        response = f"🚚 Live Collection Schedule, {user.name}!\n\n"
        for v in vehicles:
            response += f"**{v['route']}**\n"
            response += f"Driver: {v['driver_name']} | ETA: {v['eta_minutes']} min\n\n"
        response += "💡 Pro tip: Stay alert for your scheduled collections to keep bins organized!"
        return response
    
    
    if any(word in msg_lower for word in ["thank", "thanks", "appreciate"]):
        responses = [
            f"You're welcome, {user.name}! 😊 Keep up the amazing work!",
            f"Happy to help! 🌱 You're making the planet cleaner, one report at a time!",
            f"Anytime! 💚 Remember: every little bit helps!"
        ]
        return random.choice(responses)
    
    if "sorry" in msg_lower or "don't know" in msg_lower:
        return f"No worries at all, {user.name}! 😊 I'm here to learn together. Ask me about:\n• Waste types 🗑️\n• Recycling tips ♻️\n• Bin locations 📍\n• Your stats 🏆"
    

    responses = [
        f"That's a great question, {user.name}! 🤔 Tell me more - what specifically would you like to know?",
        f"Interesting! {user.name} 💭 Can you give me more details?",
        f"Good thinking! 💡 What aspect interests you most?",
        f"I like the way you think, {user.name}! 🌟 Let me help with that!",
    ]
    return random.choice(responses)

# API

@app.get("/")
async def root():
    return {
        "message": "CleanQuest Ultimate AI v5.0",
        "features": ["Human-like chat", "Gamification", "Leaderboard", "Community", "Real-time tracking"]
    }

@app.get("/api/bins")
async def get_bins():
    return list(trash_bins_db.values())

@app.get("/api/vehicles")
async def get_vehicles():
    return list(vehicles_db.values())

@app.get("/api/user/{user_id}")
async def get_user_stats(user_id: str):
    user = get_user(user_id)
    badge_emoji = BADGES[user.badge]["emoji"]
    return {
        "id": user.id,
        "name": user.name,
        "points": user.points,
        "badge": f"{badge_emoji} {user.badge}",
        "reports": user.reports,
        "streak": user.streak
    }

@app.get("/api/leaderboard")
async def get_leaderboard():
    top_users = sorted(users_db.values(), key=lambda x: x.points, reverse=True)[:10]
    return [
        {
            "rank": i+1,
            "name": user.name,
            "points": user.points,
            "badge": f"{BADGES[user.badge]['emoji']} {user.badge}"
        }
        for i, user in enumerate(top_users)
    ]

@app.post("/ai/chat")
async def ai_chat(message: ChatMessage):
    """Human-like conversational AI"""
    try:
        user_id = message.user_id or "anonymous"
        response = generate_human_ai_response(message.message, user_id, message.user_location)
        
        if user_id not in chat_history:
            chat_history[user_id] = []
        
        chat_history[user_id].append({
            "timestamp": datetime.now().isoformat(),
            "user": message.message,
            "ai": response
        })
        
        return {"response": response, "user_id": user_id}
    except Exception as e:
        return {"response": f"Oops! Something went wrong. Let me try again! 😅", "error": str(e)}

@app.post("/ai/report-waste")
async def report_waste(user_id: str, waste_type: str):
    """Award points for reporting waste"""
    try:
        points = WASTE_KNOWLEDGE.get(waste_type, {}).get("points", 50)
        add_points(user_id, points)
        user = get_user(user_id)
        
        return {
            "message": f"🎉 Awesome! +{points} points! You now have {user.points} points!",
            "points": user.points,
            "badge": user.badge
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*70)
    print("🤖 CleanQuest Ultimate AI v5.0 - Human-Like Chat + Gamification")
    print("="*70)
    print("✅ Server starting on http://localhost:8000")
    print("🏆 Features: Leaderboard, Points, Badges, Human Chat")
    print("="*70 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)