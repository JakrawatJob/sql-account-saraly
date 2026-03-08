"""
Database setup and data loading script
Creates SQLite database and loads data from CSV files
"""

import sqlite3
import pandas as pd
import os
from pathlib import Path

# Get the project root directory
PROJECT_ROOT = Path(__file__).parent.parent
DB_PATH = PROJECT_ROOT / "database" / "employees.db"
CSV_DIR = PROJECT_ROOT

def create_database():
    """Create SQLite database and tables"""
    # Create database directory if it doesn't exist
    os.makedirs(DB_PATH.parent, exist_ok=True)
    
    # Remove existing database if it exists
    if DB_PATH.exists():
        os.remove(DB_PATH)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create Worker table
    cursor.execute("""
        CREATE TABLE Worker (
            WORKER_ID INTEGER PRIMARY KEY,
            FIRST_NAME TEXT NOT NULL,
            LAST_NAME TEXT NOT NULL,
            SALARY INTEGER NOT NULL,
            JOINING_DATE TEXT NOT NULL,
            DEPARTMENT TEXT NOT NULL
        )
    """)
    
    # Create Bonus table
    cursor.execute("""
        CREATE TABLE Bonus (
            WORKER_REF_ID INTEGER,
            BONUS_AMOUNT INTEGER NOT NULL,
            BONUS_DATE TEXT NOT NULL,
            FOREIGN KEY (WORKER_REF_ID) REFERENCES Worker(WORKER_ID)
        )
    """)
    
    # Create Title table
    cursor.execute("""
        CREATE TABLE Title (
            WORKER_REF_ID INTEGER,
            WORKER_TITLE TEXT NOT NULL,
            AFFECTED_FROM TEXT NOT NULL,
            FOREIGN KEY (WORKER_REF_ID) REFERENCES Worker(WORKER_ID)
        )
    """)
    
    conn.commit()
    return conn, cursor

def load_data(conn, cursor):
    """Load data from CSV files into database"""
    
    # Load Worker data
    worker_df = pd.read_csv(CSV_DIR / "worker.csv")
    worker_df.to_sql('Worker', conn, if_exists='append', index=False)
    print(f"Loaded {len(worker_df)} workers")
    
    # Load Bonus data
    bonus_df = pd.read_csv(CSV_DIR / "bonus.csv")
    bonus_df.to_sql('Bonus', conn, if_exists='append', index=False)
    print(f"Loaded {len(bonus_df)} bonus records")
    
    # Load Title data
    title_df = pd.read_csv(CSV_DIR / "title.csv")
    title_df.to_sql('Title', conn, if_exists='append', index=False)
    print(f"Loaded {len(title_df)} title records")
    
    # Get all worker IDs
    cursor.execute("SELECT WORKER_ID FROM Worker")
    all_worker_ids = set(row[0] for row in cursor.fetchall())
    
    # Get worker IDs that have titles
    cursor.execute("SELECT DISTINCT WORKER_REF_ID FROM Title")
    workers_with_titles = set(row[0] for row in cursor.fetchall())
    
    # Add default "Executive" title for workers without titles
    workers_without_titles = all_worker_ids - workers_with_titles
    for worker_id in workers_without_titles:
        cursor.execute("""
            INSERT INTO Title (WORKER_REF_ID, WORKER_TITLE, AFFECTED_FROM)
            VALUES (?, ?, ?)
        """, (worker_id, 'Executive', '2014-01-01 00:00:00'))
    
    if workers_without_titles:
        print(f"Added default 'Executive' title for {len(workers_without_titles)} workers")
    
    conn.commit()

def setup_database():
    """Main function to setup database"""
    print("Setting up database...")
    conn, cursor = create_database()
    load_data(conn, cursor)
    print(f"Database created successfully at {DB_PATH}")
    return conn

if __name__ == "__main__":
    conn = setup_database()
    conn.close()
