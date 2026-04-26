"""
Seed Data Script — Populates the database with initial institutional hierarchy,
users, routing rules, and keyword mappings.

Run with: python seed_data.py
"""
import sys
import os

# Ensure we can import from the backend directory
sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal, engine
from models.models import Base, User, HierarchyConfig, RoutingRule, KeywordMap
from passlib.context import CryptContext

Base.metadata.create_all(bind=engine)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
db = SessionLocal()


def seed():
    print("🌱 Seeding database...")

    # ── Hierarchy Configuration ────────────────────────────────────────────
    hierarchy_data = [
        {"role": "Vice Chancellor",         "authority_level": 1, "description": "Highest authority"},
        {"role": "Registrar",               "authority_level": 1, "description": "Administrative head"},
        {"role": "Director",                "authority_level": 2, "description": "Institute director"},
        {"role": "Dean",                    "authority_level": 2, "description": "Faculty/Academic Dean", "must_cc_above_level": 1},
        {"role": "Deputy Registrar",        "authority_level": 3, "description": "Deputy admin head"},
        {"role": "HOD",                     "authority_level": 3, "description": "Head of Department", "must_cc_above_level": 2},
        {"role": "Professor",               "authority_level": 4, "description": "Senior faculty"},
        {"role": "Administrative Officer",  "authority_level": 4, "description": "Admin officer"},
        {"role": "Associate Professor",     "authority_level": 4, "description": "Associate faculty"},
        {"role": "Assistant Professor",     "authority_level": 5, "description": "Junior faculty"},
        {"role": "Faculty",                 "authority_level": 5, "description": "General faculty member"},
        {"role": "Lab Assistant",           "authority_level": 6, "description": "Lab support"},
    ]

    for h in hierarchy_data:
        existing = db.query(HierarchyConfig).filter(HierarchyConfig.role == h["role"]).first()
        if not existing:
            db.add(HierarchyConfig(**h))

    # ── Users ──────────────────────────────────────────────────────────────
    users_data = [
        {
            "email": "mediator@institution.edu",
            "name": "Admin Mediator",
            "role": "Administrative Officer",
            "department": "Administration",
            "authority_level": 4,
            "is_mediator": True,
            "password": "mediator123",
        },
        {
            "email": "registrar@institution.edu",
            "name": "Dr. R. Sharma",
            "role": "Registrar",
            "department": "Administration",
            "authority_level": 1,
            "is_mediator": False,
            "password": "reg123",
        },
        {
            "email": "dean.engineering@institution.edu",
            "name": "Prof. A. Kumar",
            "role": "Dean",
            "department": "Engineering",
            "authority_level": 2,
            "is_mediator": False,
            "password": "dean123",
        },
        {
            "email": "dean.science@institution.edu",
            "name": "Prof. B. Patel",
            "role": "Dean",
            "department": "Sciences",
            "authority_level": 2,
            "is_mediator": False,
            "password": "dean456",
        },
        {
            "email": "hod.cse@institution.edu",
            "name": "Dr. C. Reddy",
            "role": "HOD",
            "department": "Computer Science",
            "authority_level": 3,
            "is_mediator": False,
            "password": "hod123",
        },
        {
            "email": "hod.ece@institution.edu",
            "name": "Dr. D. Singh",
            "role": "HOD",
            "department": "Electronics",
            "authority_level": 3,
            "is_mediator": False,
            "password": "hod456",
        },
        {
            "email": "hod.mech@institution.edu",
            "name": "Dr. E. Verma",
            "role": "HOD",
            "department": "Mechanical",
            "authority_level": 3,
            "is_mediator": False,
            "password": "hod789",
        },
        {
            "email": "prof.john@institution.edu",
            "name": "Prof. John D.",
            "role": "Professor",
            "department": "Computer Science",
            "authority_level": 4,
            "is_mediator": False,
            "password": "prof123",
        },
        {
            "email": "faculty.mary@institution.edu",
            "name": "Ms. Mary K.",
            "role": "Faculty",
            "department": "Electronics",
            "authority_level": 5,
            "is_mediator": False,
            "password": "fac123",
        },
        {
            "email": "admin.finance@institution.edu",
            "name": "Mr. F. Nair",
            "role": "Administrative Officer",
            "department": "Finance",
            "authority_level": 4,
            "is_mediator": False,
            "password": "fin123",
        },
    ]

    for u in users_data:
        existing = db.query(User).filter(User.email == u["email"]).first()
        if not existing:
            hashed = pwd_context.hash(u.pop("password"))
            db.add(User(**u, hashed_password=hashed))

    # ── Routing Rules ──────────────────────────────────────────────────────
    routing_rules = [
        {
            "name": "Financial → Registrar + Admin",
            "from_role": "HOD",
            "to_role": "Dean",
            "intent_filter": "Financial",
            "priority_boost": 1,
        },
        {
            "name": "Compliance → All Deans",
            "from_role": "Registrar",
            "to_role": "Dean",
            "intent_filter": "Compliance",
            "priority_boost": 1,
        },
        {
            "name": "Urgent → Immediate Superior",
            "from_role": "Faculty",
            "to_role": "HOD",
            "intent_filter": "Urgent",
            "priority_boost": 2,
        },
        {
            "name": "Approval from Faculty → HOD first",
            "from_role": "Faculty",
            "to_role": "HOD",
            "intent_filter": "Approval Required",
            "priority_boost": 1,
        },
    ]

    for r in routing_rules:
        existing = db.query(RoutingRule).filter(RoutingRule.name == r["name"]).first()
        if not existing:
            db.add(RoutingRule(**r))

    # ── Keyword Mappings ───────────────────────────────────────────────────
    keyword_data = [
        {"keyword": "nba", "department": "Examination", "intent_hint": "Compliance"},
        {"keyword": "naac", "department": "Administration", "intent_hint": "Compliance"},
        {"keyword": "accreditation", "department": "Administration", "intent_hint": "Compliance"},
        {"keyword": "lab equipment", "department": "Computer Science", "intent_hint": "Financial"},
        {"keyword": "budget", "department": "Finance", "intent_hint": "Financial"},
        {"keyword": "salary", "department": "Finance", "intent_hint": "Financial"},
        {"keyword": "exam", "department": "Examination", "intent_hint": "Action Required"},
        {"keyword": "result", "department": "Examination", "intent_hint": "Informational"},
        {"keyword": "hostel", "department": "Hostel", "intent_hint": "Action Required"},
        {"keyword": "sports", "department": "Sports", "intent_hint": "Informational"},
        {"keyword": "research", "department": "Research", "intent_hint": "Action Required"},
        {"keyword": "phd", "department": "Research", "intent_hint": "Action Required"},
        {"keyword": "thesis", "department": "Research", "intent_hint": "Action Required"},
        {"keyword": "admission", "department": "Student Affairs", "intent_hint": "Action Required"},
        {"keyword": "scholarship", "department": "Student Affairs", "intent_hint": "Financial"},
        {"keyword": "library", "department": "Library", "intent_hint": "Action Required"},
    ]

    for kw in keyword_data:
        existing = db.query(KeywordMap).filter(KeywordMap.keyword == kw["keyword"]).first()
        if not existing:
            db.add(KeywordMap(**kw))

    db.commit()
    print("✅ Database seeded successfully!")
    print("\n📋 Mediator Login Credentials:")
    print("   Email:    mediator@institution.edu")
    print("   Password: mediator123")
    print("\n📋 Other test accounts:")
    print("   registrar@institution.edu / reg123")
    print("   dean.engineering@institution.edu / dean123")
    print("   hod.cse@institution.edu / hod123")
    db.close()


if __name__ == "__main__":
    seed()
