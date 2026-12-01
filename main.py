from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import router
from app.core.config import settings

# ─── CRITICAL: Validate LLM Config Before Server Starts ───────────────────────
print("\n" + "="*80)
print("🔍 STARTUP VALIDATION: Checking LLM Configuration...")
print("="*80)
try:
    settings.validate_llm_config()
    print(f"✅ LLM Provider: {settings.LLM_PROVIDER}")
    print("✅ API Key validation passed")
except ValueError as e:
    print(f"\n{e}\n")
    print("="*80)
    raise SystemExit(1)
print("="*80 + "\n")

app = FastAPI(
    title="Personal Knowledge AI",
    description="A Persistent RAG-Based Student Intelligence System",
    version="1.0.0"
)

# Set up CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router.api_router, prefix="/api")

@app.on_event("startup")
async def startup_event():
    # FINAL SELF-HEALING RECOVERY (Phase 11)
    import sqlite3 as sql
    import os
    from app.database.session import engine
    from app.core.security import get_password_hash
    
    db_file = str(engine.url).replace('sqlite:///', '')
    print(f"DEBUG: STARTUP - Self-Healing Core active on: {db_file}")
    
    if os.path.exists(db_file):
        try:
            conn = sql.connect(db_file)
            cursor = conn.cursor()
            
            # 1. Audit Columns
            cursor.execute("PRAGMA table_info(users)")
            columns_info = cursor.fetchall()
            existing = [c[1].lower() for c in columns_info]
            print(f"DEBUG: START_UP - Existing columns in 'users': {existing}")
            
            cursor.execute("PRAGMA table_info(folders)")
            f_columns_info = cursor.fetchall()
            f_existing = [c[1].lower() for c in f_columns_info]
            print(f"DEBUG: START_UP - Existing columns in 'folders': {f_existing}")
            
            # 2. Repair Structural Mismatches
            required = {
                'hashed_password': 'TEXT',
                'subjects': 'TEXT DEFAULT "General Research"',
                'projects': 'TEXT DEFAULT "Antigravity Workspace"',
                'bio': 'TEXT DEFAULT "Scholar"',
                'academic_level': 'TEXT DEFAULT "Researcher"',
                'theme': 'TEXT DEFAULT "dark"'
            }
            
            for k, v in required.items():
                if k.lower() not in existing:
                    print(f"DEBUG: Self-Healing - Injecting missing column: {k}")
                    try:
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {k} {v}")
                    except sql.OperationalError as e:
                        if "duplicate column name" in str(e).lower():
                             print(f"DEBUG: Self-Healing - Column {k} already exists (skipping).")
                        else:
                             raise e
                             
            if "module" not in f_existing:
                print(f"DEBUG: Self-Healing - Injecting missing column: module in folders")
                try:
                    cursor.execute(f"ALTER TABLE folders ADD COLUMN module TEXT DEFAULT 'project'")
                except sql.OperationalError as e:
                    pass
            
            # 3. Force-Activate Primary Researcher Account
            email = 'shreyareddyak@gmail.com'
            hashed = get_password_hash('shreya123')
            
            # Check if user exists first to decide whether to update or insert
            cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
            user_exists = cursor.fetchone()
            
            if user_exists:
                cursor.execute(
                    "UPDATE users SET username=?, hashed_password=?, subjects=?, projects=?, bio=?, academic_level=?, theme=? WHERE email=?",
                    (email, hashed, 'General Research', 'Personal Workspace', 'Scholar', 'Researcher', 'dark', email)
                )
            else:
                cursor.execute(
                    "INSERT INTO users (username, email, hashed_password, subjects, projects, bio, academic_level, theme) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (email, email, hashed, 'General Research', 'Personal Workspace', 'Scholar', 'Researcher', 'dark')
                )
            
            conn.commit()
            conn.close()
            print("DEBUG: STARTUP - Self-Healing Recovery Successful. Connection Port 8000 is open.")
        except Exception as e:
            print(f"DEBUG: STARTUP - Self-Healing Encountered Error: {e}")

@app.get("/")
def read_root():
    return {"message": "Welcome to Personal Knowledge AI API"}

