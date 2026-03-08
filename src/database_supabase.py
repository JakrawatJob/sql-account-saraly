"""
Supabase database setup and data loading script
Creates tables in Supabase and loads data from CSV files
"""

import os
import pandas as pd
from pathlib import Path
from supabase import create_client, Client
from dotenv import load_dotenv
load_dotenv()
# Get the project root directory
PROJECT_ROOT = Path(__file__).parent.parent
CSV_DIR = PROJECT_ROOT

# Supabase credentials from environment variables
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

def get_supabase_client() -> Client:
    """Create Supabase client"""
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def create_tables(supabase: Client):
    """Create tables in Supabase"""
    # Note: Tables should be created via Supabase Dashboard SQL Editor
    # This function is for reference only
    print("Note: Please create tables in Supabase Dashboard SQL Editor:")
    print("""
    CREATE TABLE "Worker" (
        "WORKER_ID" INTEGER PRIMARY KEY,
        "FIRST_NAME" TEXT NOT NULL,
        "LAST_NAME" TEXT NOT NULL,
        "SALARY" INTEGER NOT NULL,
        "JOINING_DATE" TIMESTAMP NOT NULL,
        "DEPARTMENT" TEXT NOT NULL
    );

    CREATE TABLE "Bonus" (
        "WORKER_REF_ID" INTEGER REFERENCES "Worker"("WORKER_ID"),
        "BONUS_AMOUNT" INTEGER NOT NULL,
        "BONUS_DATE" TIMESTAMP NOT NULL
    );

    CREATE TABLE "Title" (
        "WORKER_REF_ID" INTEGER REFERENCES "Worker"("WORKER_ID"),
        "WORKER_TITLE" TEXT NOT NULL,
        "AFFECTED_FROM" TIMESTAMP NOT NULL
    );
    """)

def load_data_to_supabase(supabase: Client):
    """Load data from CSV files into Supabase"""
    
    # Clear existing data (optional - comment out if you want to keep existing data)
    try:
        supabase.table("Title").delete().neq("WORKER_REF_ID", 0).execute()
        supabase.table("Bonus").delete().neq("WORKER_REF_ID", 0).execute()
        supabase.table("Worker").delete().neq("WORKER_ID", 0).execute()
        print("Cleared existing data")
    except Exception as e:
        print(f"Note: Could not clear existing data: {e}")
    
    # Load Worker data
    worker_df = pd.read_csv(CSV_DIR / "worker.csv")
    # Convert column names to match Supabase (with quotes for case sensitivity)
    worker_data = []
    for _, row in worker_df.iterrows():
        worker_data.append({
            "WORKER_ID": int(row["WORKER_ID"]),
            "FIRST_NAME": str(row["FIRST_NAME"]),
            "LAST_NAME": str(row["LAST_NAME"]),
            "SALARY": int(row["SALARY"]),
            "JOINING_DATE": str(row["JOINING_DATE"]),
            "DEPARTMENT": str(row["DEPARTMENT"])
        })
    
    # Insert in batches
    batch_size = 100
    for i in range(0, len(worker_data), batch_size):
        batch = worker_data[i:i+batch_size]
        supabase.table("Worker").insert(batch).execute()
    
    print(f"Loaded {len(worker_df)} workers")
    
    # Load Bonus data
    bonus_df = pd.read_csv(CSV_DIR / "bonus.csv")
    bonus_data = []
    for _, row in bonus_df.iterrows():
        bonus_data.append({
            "WORKER_REF_ID": int(row["WORKER_REF_ID"]),
            "BONUS_AMOUNT": int(row["BONUS_AMOUNT"]),
            "BONUS_DATE": str(row["BONUS_DATE"])
        })
    
    for i in range(0, len(bonus_data), batch_size):
        batch = bonus_data[i:i+batch_size]
        supabase.table("Bonus").insert(batch).execute()
    
    print(f"Loaded {len(bonus_df)} bonus records")
    
    # Load Title data
    title_df = pd.read_csv(CSV_DIR / "title.csv")
    title_data = []
    for _, row in title_df.iterrows():
        title_data.append({
            "WORKER_REF_ID": int(row["WORKER_REF_ID"]),
            "WORKER_TITLE": str(row["WORKER_TITLE"]),
            "AFFECTED_FROM": str(row["AFFECTED_FROM"])
        })
    
    for i in range(0, len(title_data), batch_size):
        batch = title_data[i:i+batch_size]
        supabase.table("Title").insert(batch).execute()
    
    print(f"Loaded {len(title_df)} title records")
    
    # Get all worker IDs
    workers_response = supabase.table("Worker").select("WORKER_ID").execute()
    all_worker_ids = set([w["WORKER_ID"] for w in workers_response.data])
    
    # Get worker IDs that have titles
    titles_response = supabase.table("Title").select("WORKER_REF_ID").execute()
    workers_with_titles = set([t["WORKER_REF_ID"] for t in titles_response.data])
    
    # Add default "Executive" title for workers without titles
    workers_without_titles = all_worker_ids - workers_with_titles
    for worker_id in workers_without_titles:
        supabase.table("Title").insert({
            "WORKER_REF_ID": worker_id,
            "WORKER_TITLE": "Executive",
            "AFFECTED_FROM": "2014-01-01 00:00:00"
        }).execute()
    
    if workers_without_titles:
        print(f"Added default 'Executive' title for {len(workers_without_titles)} workers")

def setup_supabase_database():
    """Main function to setup Supabase database"""
    print("Setting up Supabase database...")
    supabase = get_supabase_client()
    create_tables(supabase)
    load_data_to_supabase(supabase)
    print("Database setup completed successfully!")
    return supabase

if __name__ == "__main__":
    setup_supabase_database()
