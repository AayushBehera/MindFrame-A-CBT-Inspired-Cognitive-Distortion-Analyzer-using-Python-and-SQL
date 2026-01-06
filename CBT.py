"""
================================================================================
PROJECT: Cognitive Distortion Annotator (CBT-Inspired Mini Project)
AUTHOR:  Aayush Behera
GITHUB:  https://github.com/AayushBehera
LINKEDIN: https://www.linkedin.com/in/aayush-behera-203928371/
================================================================================

Description:
A CLI-based tool to track negative thoughts, tag cognitive distortions, 
and analyze emotional improvement through reframing.

Tech Stack: Python 3, SQLite3
Key Concepts: Normalization, Foreign Keys, Aggregations, Group Concatenation.
"""

import sqlite3
import sys
from datetime import datetime

# --- Database Configuration ---
DB_NAME = "cognitive_db.sqlite"

def get_db_connection():
    """Establishes connection to the SQLite database."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row # Allows accessing columns by name (e.g., row['id'])
    return conn

def initialize_db():
    """
    Creates the schema if it doesn't exist.
    Includes Foreign Keys with CASCADE DELETE for referential integrity.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Table for Thoughts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS thoughts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            situation TEXT NOT NULL,
            automatic_thought TEXT NOT NULL,
            emotion TEXT NOT NULL,
            intensity INTEGER CHECK(intensity BETWEEN 1 AND 10)
        );
    """)

    # 2. Table for Static Distortions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS distortions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
    """)

    # 3. Link Table (Many-to-Many)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS thought_distortions (
            thought_id INTEGER,
            distortion_id INTEGER,
            PRIMARY KEY (thought_id, distortion_id),
            FOREIGN KEY (thought_id) REFERENCES thoughts(id) ON DELETE CASCADE,
            FOREIGN KEY (distortion_id) REFERENCES distortions(id)
        );
    """)

    # 4. Table for Reframed Thoughts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reframed_thoughts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thought_id INTEGER UNIQUE NOT NULL,
            new_thought TEXT NOT NULL,
            new_intensity INTEGER CHECK(new_intensity BETWEEN 1 AND 10),
            FOREIGN KEY (thought_id) REFERENCES thoughts(id) ON DELETE CASCADE
        );
    """)

    # Seed Distortions (Static Data)
    distortions_list = [
        (1, 'All-or-Nothing', 'Black-and-white thinking'),
        (2, 'Overgeneralization', 'Seeing a pattern based on one event'),
        (3, 'Mental Filter', 'Focusing only on the bad'),
        (4, 'Catastrophizing', 'Expecting the worst'),
        (5, 'Should Statements', 'Using "should" to criticize'),
        (6, 'Labeling', 'Assigning global labels to self/others')
    ]
    
    cursor.executemany("INSERT OR IGNORE INTO distortions (id, name, description) VALUES (?, ?, ?)", distortions_list)
    
    conn.commit()
    conn.close()
    # Splash Screen with Links
    print("\n" + "="*60)
    print(" DATABASE INITIALIZED SUCCESSFULLY")
    print(" Developer: Aayush Behera")
    print(f" GitHub:   https://github.com/AayushBehera")
    print(f" LinkedIn: https://www.linkedin.com/in/aayush-behera-203928371/")
    print("="*60 + "\n")

# --- Helper Functions ---

def display_distortions(conn):
    """Prints the list of available distortions for the user to select."""
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM distortions")
    rows = cursor.fetchall()
    print("\nAvailable Cognitive Distortions:")
    print("-" * 50)
    for row in rows:
        print(f"{row['id']}. {row['name']}")
        print(f"   ({row['description']})")
    print("-" * 50)

def get_thoughts(conn):
    """Retrieves recent thoughts for display or selection."""
    cursor = conn.cursor()
    cursor.execute("SELECT id, situation, date(date_time) as day FROM thoughts ORDER BY id DESC LIMIT 10")
    return cursor.fetchall()

# --- Core CRUD Features ---

def add_thought():
    print("\n[1] --- Log New Thought ---")
    situation = input("Situation: ")
    auto_thought = input("Automatic Negative Thought: ")
    emotion = input("Emotion (e.g., Sadness, Anxiety): ")
    
    while True:
        try:
            intensity = int(input("Intensity (1-10): "))
            if 1 <= intensity <= 10: break
            print("Please enter a number between 1 and 10.")
        except ValueError:
            print("Invalid input.")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Insert Thought
    cursor.execute("""
        INSERT INTO thoughts (situation, automatic_thought, emotion, intensity) 
        VALUES (?, ?, ?, ?)
    """, (situation, auto_thought, emotion, intensity))
    
    thought_id = cursor.lastrowid
    
    # Tag Distortions
    display_distortions(conn)
    print("Enter Distortion IDs separated by commas (e.g., 1,4). Leave blank if none.")
    choices = input("Selected IDs: ").strip()
    
    if choices:
        try:
            ids = [int(x.strip()) for x in choices.split(',')]
            for d_id in ids:
                cursor.execute("INSERT INTO thought_distortions (thought_id, distortion_id) VALUES (?, ?)", 
                               (thought_id, d_id))
        except ValueError:
            print("Invalid input format. Distortions not saved.")

    conn.commit()
    conn.close()
    print(f"[Success] Thought logged with ID {thought_id}.")

def add_reframed_thought():
    print("\n[2] --- Reframe a Thought ---")
    conn = get_db_connection()
    thoughts = get_thoughts(conn)
    
    if not thoughts:
        print("No thoughts found. Please add a thought first.")
        conn.close()
        return

    print("\nRecent Thoughts:")
    for t in thoughts:
        print(f"ID: {t['id']} | {t['day']} | {t['situation'][:40]}...")
    
    try:
        t_id = int(input("\nEnter Thought ID to reframe: "))
    except ValueError:
        print("Invalid ID.")
        conn.close()
        return

    # Check existence
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM reframed_thoughts WHERE thought_id = ?", (t_id,))
    existing = cursor.fetchone()

    if existing:
        print("This thought is already reframed. Updating existing record...")

    new_thought = input("Enter the balanced/realistic thought: ")
    while True:
        try:
            new_intensity = int(input("New Intensity (1-10): "))
            if 1 <= new_intensity <= 10: break
            print("Number 1-10 please.")
        except ValueError:
            pass

    if existing:
        cursor.execute("""
            UPDATE reframed_thoughts SET new_thought = ?, new_intensity = ? 
            WHERE thought_id = ?
        """, (new_thought, new_intensity, t_id))
    else:
        cursor.execute("""
            INSERT INTO reframed_thoughts (thought_id, new_thought, new_intensity)
            VALUES (?, ?, ?)
        """, (t_id, new_thought, new_intensity))

    conn.commit()
    conn.close()
    print("[Success] Reframing saved.")

def view_history():
    print("\n[3] --- Thought Journal (History) ---")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Uses LEFT JOIN to ensure all thoughts are shown, even without tags/reframe
    # GROUP_CONCAT aggregates multiple tags into one cell
    query = """
        SELECT 
            t.id, 
            date(t.date_time) as date, 
            t.situation, 
            t.emotion, 
            t.intensity,
            GROUP_CONCAT(d.name, ', ') as tags,
            r.new_intensity
        FROM thoughts t
        LEFT JOIN thought_distortions td ON t.id = td.thought_id
        LEFT JOIN distortions d ON td.distortion_id = d.id
        LEFT JOIN reframed_thoughts r ON t.id = r.thought_id
        GROUP BY t.id
        ORDER BY t.date_time DESC
    """
    
    cursor.execute(query)
    rows = cursor.fetchall()
    
    if not rows:
        print("No thoughts found.")
    else:
        print(f"{'ID':<5} {'Date':<12} {'Emotion':<10} {'Int':<4} {'Reframed':<8} | Tags")
        print("-" * 90)
        for row in rows:
            reframed_val = f"-> {row['new_intensity']}" if row['new_intensity'] else "No"
            tags = row['tags'] if row['tags'] else "-"
            sit = (row['situation'][:35] + '..') if len(row['situation']) > 35 else row['situation']
            
            print(f"{row['id']:<5} {row['date']:<12} {row['emotion']:<10} {row['intensity']:<4} {reframed_val:<8} | {tags}")
            
    conn.close()

def search_thoughts():
    print("\n[4] --- Search Thoughts ---")
    keyword = input("Enter keyword (e.g., 'work', 'fail'): ")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # SQL LIKE operator for pattern matching
    query = """
        SELECT id, date_time, situation, automatic_thought, emotion 
        FROM thoughts 
        WHERE situation LIKE ? OR automatic_thought LIKE ?
        ORDER BY date_time DESC
    """
    
    search_pattern = f"%{keyword}%"
    cursor.execute(query, (search_pattern, search_pattern))
    rows = cursor.fetchall()
    
    if not rows:
        print(f"No thoughts found containing '{keyword}'.")
    else:
        print(f"\nFound {len(rows)} entries matching '{keyword}':")
        for row in rows:
            print(f"ID: {row['id']} | {row['date_time']} | {row['situation']}")
            
    conn.close()

def delete_thought():
    print("\n[6] --- Delete a Thought ---")
    view_history()
    conn = get_db_connection()
    
    try:
        t_id = int(input("\nEnter the Thought ID to delete: "))
        
        # Validation check before deleting
        check = conn.execute("SELECT situation FROM thoughts WHERE id = ?", (t_id,)).fetchone()
        if not check:
            print("ID not found.")
            conn.close()
            return

        confirm = input(f"Are you sure you want to delete '{check['situation']}'? (yes/no): ")
        if confirm.lower() == 'yes':
            conn.execute("DELETE FROM thoughts WHERE id = ?", (t_id,))
            conn.commit()
            print("[Success] Thought and all related data (tags/reframe) deleted automatically.")
        else:
            print("Cancelled.")
            
    except ValueError:
        print("Invalid ID.")
    finally:
        conn.close()

def show_analysis():
    print("\n[5] --- Analysis Reports ---")
    conn = get_db_connection()
    cursor = conn.cursor()

    # Report 1: Most Used Distortions
    print("\n1. Most Frequent Distortions:")
    print("-" * 40)
    query1 = """
        SELECT d.name, COUNT(td.thought_id) as count 
        FROM distortions d
        JOIN thought_distortions td ON d.id = td.distortion_id
        GROUP BY d.name
        ORDER BY count DESC
    """
    cursor.execute(query1)
    rows = cursor.fetchall()
    if rows:
        for row in rows:
            print(f"{row['name']}: {row['count']} times")
    else:
        print("No distortion data available yet.")

    # Report 2: Emotion Reduction
    print("\n2. Average Intensity Reduction by Emotion:")
    print("-" * 40)
    query2 = """
        SELECT t.emotion, AVG(t.intensity - r.new_intensity) as avg_reduction
        FROM thoughts t
        JOIN reframed_thoughts r ON t.id = r.thought_id
        GROUP BY t.emotion
        ORDER BY avg_reduction DESC
    """
    cursor.execute(query2)
    rows = cursor.fetchall()
    if rows:
        for row in rows:
            print(f"{row['emotion']}: -{row['avg_reduction']:.2f} points on average")
    else:
        print("No reframed thoughts available yet for analysis.")

    conn.close()

# --- Main Application Loop ---

def main():
    # Initialize DB on startup
    initialize_db()
    
    while True:
        print("\n=== Cognitive Distortion Annotator ===")
        print("1. Log New Thought")
        print("2. Add/Update Reframed Thought")
        print("3. View Thought Journal (History)")
        print("4. Search Thoughts")
        print("5. View Analysis Reports")
        print("6. Delete a Thought")
        print("7. Exit")
        
        choice = input("Enter choice (1-7): ")
        
        if choice == '1':
            add_thought()
        elif choice == '2':
            add_reframed_thought()
        elif choice == '3':
            view_history()
        elif choice == '4':
            search_thoughts()
        elif choice == '5':
            show_analysis()
        elif choice == '6':
            delete_thought()
        elif choice == '7':
            print("\nThank you for using the tool. Stay mindful!")
            print("Connect with me: https://www.linkedin.com/in/aayush-behera-203928371/")
            sys.exit()
        else:
            print("Invalid choice, please try again.")

if __name__ == "__main__":
    main()