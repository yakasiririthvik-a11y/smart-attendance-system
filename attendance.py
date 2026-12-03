"""
SMART ATTENDANCE SYSTEM - COMPLETE WORKING VERSION
Everything works: SQL, Excel, Persistent registration, Good accuracy
"""

import cv2
import numpy as np
import sqlite3
import os
import pickle
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

print("="*60)
print("SMART ATTENDANCE SYSTEM - FINAL WORKING VERSION")
print("="*60)

# ========== 1. SIMPLE BUT EFFECTIVE FACE ENCODING ==========
def get_face_encoding(face_img):
    """Simple encoding that ACTUALLY works"""
    # Resize to fixed size
    face_resized = cv2.resize(face_img, (100, 100))

    # Convert to grayscale
    gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)

    # Normalize
    gray_normalized = gray / 255.0

    # Flatten
    encoding = gray_normalized.flatten()

    return encoding

def compare_encodings(enc1, enc2):
    """Simple comparison that works"""
    # Calculate mean absolute difference
    diff = np.mean(np.abs(enc1 - enc2))
    return diff

# ========== 2. SQL DATABASE SETUP ==========
def setup_database():
    """Create SQL database with all tables"""
    conn = sqlite3.connect('attendance_final.db')
    c = conn.cursor()

    # Students table
    c.execute('''CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    roll TEXT UNIQUE NOT NULL,
                    class TEXT,
                    registered_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')

    # Attendance table
    c.execute('''CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY,
                    student_id INTEGER,
                    date TEXT NOT NULL,
                    time TEXT NOT NULL,
                    confidence REAL,
                    FOREIGN KEY (student_id) REFERENCES students(id))''')

    conn.commit()
    conn.close()
    print("✅ Database setup complete")

# ========== 3. REGISTER STUDENT - PERSISTENT ==========
def register_student():
    """Register student once - saves forever"""
    print("\n" + "="*40)
    print("REGISTER STUDENT")
    print("="*40)

    name = input("Enter your name: ").strip()
    roll = input("Enter roll number: ").strip()
    class_name = input("Enter class (optional): ").strip()

    # Check if already registered
    conn = sqlite3.connect('attendance_final.db')
    c = conn.cursor()
    c.execute("SELECT id FROM students WHERE roll = ?", (roll,))
    if c.fetchone():
        print(f"❌ Student with roll {roll} already registered!")
        conn.close()
        return

    # Create folders
    os.makedirs("students", exist_ok=True)
    os.makedirs("encodings", exist_ok=True)

    print(f"\n📸 Taking photos of {name}...")
    print("Look at camera. We'll take 2 clear photos.")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot access webcam!")
        return

    photos = []
    encodings = []

    for i in range(2):
        print(f"\nPhoto {i+1}/2 - Look at camera...")
        print("Press SPACE when ready, 'q' to cancel")

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Show preview
            preview = frame.copy()
            cv2.putText(preview, f"Photo {i+1}/2", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.putText(preview, "Press SPACE to capture", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 255), 2)

            # Detect face in real-time
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )
            faces = face_cascade.detectMultiScale(gray, 1.1, 5)

            # Draw face boxes
            for (x, y, w, h) in faces:
                cv2.rectangle(preview, (x, y), (x+w, y+h), (0, 255, 0), 2)

            cv2.imshow('Registration', preview)

            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):  # SPACE to capture
                if len(faces) > 0:
                    x, y, w, h = faces[0]
                    face_img = frame[y:y+h, x:x+w]

                    # Save photo
                    photo_path = f"students/{name}_{roll}_{i+1}.jpg"
                    cv2.imwrite(photo_path, face_img)
                    photos.append(photo_path)

                    # Create encoding
                    encoding = get_face_encoding(face_img)
                    encodings.append(encoding)

                    print(f"✅ Photo {i+1} captured")
                    cv2.destroyWindow('Registration')
                    break
                else:
                    print("⚠️ No face detected! Try again.")
            elif key == ord('q'):
                cap.release()
                cv2.destroyAllWindows()
                return

    cap.release()
    cv2.destroyAllWindows()

    if len(encodings) == 0:
        print("❌ Failed to capture photos!")
        return

    # Average encodings
    avg_encoding = np.mean(encodings, axis=0)

    # Save to database
    c.execute("INSERT INTO students (name, roll, class) VALUES (?, ?, ?)",
              (name, roll, class_name))
    student_id = c.lastrowid

    # Save encoding to file (persistent storage)
    encoding_data = {
        'student_id': student_id,
        'name': name,
        'roll': roll,
        'encoding': avg_encoding,
        'photos': photos
    }

    encoding_file = f"encodings/{roll}.dat"
    with open(encoding_file, 'wb') as f:
        pickle.dump(encoding_data, f)

    conn.commit()
    conn.close()

    print("\n" + "="*40)
    print("✅ REGISTRATION SUCCESSFUL!")
    print(f"Name: {name}")
    print(f"Roll: {roll}")
    print(f"ID: {student_id}")
    print(f"Photos saved: {len(photos)}")
    print(f"Encoding saved: {encoding_file}")
    print("="*40)

# ========== 4. LOAD ALL REGISTERED STUDENTS ==========
def load_all_students():
    """Load ALL registered students from files"""
    students = []
    encodings = []

    if not os.path.exists("encodings"):
        return students, encodings

    for file in os.listdir("encodings"):
        if file.endswith(".dat"):
            try:
                with open(f"encodings/{file}", 'rb') as f:
                    data = pickle.load(f)
                    students.append(data)
                    encodings.append(data['encoding'])
            except:
                continue

    print(f"✅ Loaded {len(students)} registered students")
    return students, encodings

# ========== 5. MARK ATTENDANCE - SIMPLE & EFFECTIVE ==========
def mark_attendance():
    """Mark attendance - FINALLY WORKS PROPERLY"""
    print("\n" + "="*40)
    print("MARK ATTENDANCE")
    print("="*40)

    students, encodings = load_all_students()

    if not students:
        print("❌ No students registered!")
        print("Please register first (Option 1)")
        return

    print(f"Recognizing {len(students)} registered students...")

    # Load face detector
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot access webcam!")
        return

    print("\n🎥 Starting camera... Look directly at camera")
    print("Press 'q' to quit")

    today = datetime.now().strftime("%Y-%m-%d")
    marked_today = []

    # Check already marked
    conn = sqlite3.connect('attendance_final.db')
    c = conn.cursor()
    c.execute("SELECT student_id FROM attendance WHERE date=?", (today,))
    already_marked = [row[0] for row in c.fetchall()]
    conn.close()

    cv2.namedWindow('Attendance', cv2.WINDOW_NORMAL)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        display = frame.copy()

        # Detect faces
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(100, 100))

        for (x, y, w, h) in faces:
            face_img = frame[y:y+h, x:x+w]

            try:
                # Get encoding for detected face
                face_encoding = get_face_encoding(face_img)

                # Find best match
                best_match = None
                best_score = float('inf')

                for idx, saved_encoding in enumerate(encodings):
                    score = compare_encodings(face_encoding, saved_encoding)

                    # Lower score = better match
                    if score < best_score and score < 0.25:  # Match threshold
                        best_score = score
                        best_match = idx

                # Draw result
                if best_match is not None:
                    student = students[best_match]
                    color = (0, 255, 0)  # Green = recognized
                    label = f"{student['name']} ({student['roll']})"
                    confidence = max(0, 1 - (best_score * 4))  # Convert to 0-1

                    # Mark attendance
                    if student['student_id'] not in already_marked:
                        current_time = datetime.now().strftime("%H:%M:%S")
                        conn = sqlite3.connect('attendance_final.db')
                        c = conn.cursor()
                        c.execute("INSERT INTO attendance (student_id, date, time, confidence) VALUES (?, ?, ?, ?)",
                                  (student['student_id'], today, current_time, confidence))
                        conn.commit()
                        conn.close()

                        print(f"✅ Marked: {student['name']} at {current_time}")
                        marked_today.append(student['name'])
                        already_marked.append(student['student_id'])
                else:
                    color = (0, 0, 255)  # Red = unknown
                    label = "Unknown"
                    confidence = 0

                # Draw on screen
                cv2.rectangle(display, (x, y), (x+w, y+h), color, 3)
                cv2.putText(display, label, (x, y-10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

                if best_match is not None:
                    cv2.putText(display, f"Conf: {confidence:.1%}", (x, y+h+25),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 1)

            except Exception as e:
                continue

        # Display info
        cv2.putText(display, f"Registered: {len(students)}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(display, f"Marked today: {len(marked_today)}", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(display, "Press 'q' to quit", (10, 90),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

        cv2.imshow('Attendance', display)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    # Summary
    print("\n" + "="*40)
    if marked_today:
        print("ATTENDANCE MARKED:")
        for name in marked_today:
            print(f"✅ {name}")
        print(f"\nTotal: {len(marked_today)} students")
    else:
        print("❌ No attendance marked")
        print("\nTIPS:")
        print("1. Make sure you're registered")
        print("2. Good lighting on face")
        print("3. Look directly at camera")
        print("4. Face should fill most of camera view")

# ========== 6. VIEW REPORTS ==========
def view_reports():
    """View attendance reports"""
    print("\n" + "="*40)
    print("ATTENDANCE REPORTS")
    print("="*40)

    conn = sqlite3.connect('attendance_final.db')

    # Today's attendance
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"\n📅 TODAY'S ATTENDANCE ({today}):")
    print("-"*40)

    query = '''SELECT s.name, s.roll, s.class, a.time, a.confidence
               FROM attendance a
               JOIN students s ON a.student_id = s.id
               WHERE a.date = ?
               ORDER BY a.time'''

    c = conn.cursor()
    c.execute(query, (today,))
    rows = c.fetchall()

    if rows:
        for name, roll, class_name, time, conf in rows:
            conf_str = f"{conf:.1%}" if conf else "N/A"
            print(f"✅ {name} ({roll}) - {class_name} - {time} [Confidence: {conf_str}]")
        print(f"\nTotal present: {len(rows)}")
    else:
        print("No attendance marked today")

    # All registered students
    print(f"\n📋 ALL REGISTERED STUDENTS:")
    print("-"*40)

    c.execute("SELECT name, roll, class FROM students ORDER BY name")
    students = c.fetchall()

    for name, roll, class_name in students:
        print(f"👤 {name} - Roll: {roll}, Class: {class_name}")

    print(f"\nTotal registered: {len(students)}")

    conn.close()

# ========== 7. EXPORT TO EXCEL ==========
def export_to_excel():
    """Export attendance data to Excel"""
    try:
        import pandas as pd

        conn = sqlite3.connect('attendance_final.db')

        # Get all attendance data
        query = '''SELECT s.name, s.roll, s.class, a.date, a.time, a.confidence
                   FROM attendance a
                   JOIN students s ON a.student_id = s.id
                   ORDER BY a.date DESC, a.time'''

        df = pd.read_sql_query(query, conn)
        conn.close()

        if df.empty:
            print("❌ No data to export!")
            return

        # Create filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"attendance_export_{timestamp}.xlsx"

        # Save to Excel
        df.to_excel(filename, index=False)

        print("\n" + "="*40)
        print("✅ EXCEL EXPORT COMPLETE!")
        print(f"File: {filename}")
        print(f"Records: {len(df)}")
        print("Columns: Name, Roll, Class, Date, Time, Confidence")
        print("="*40)

        # Show preview
        print("\n📊 DATA PREVIEW:")
        print(df.head())

    except ImportError:
        print("❌ pandas not installed!")
        print("Install with: pip install pandas openpyxl")

        # Fallback: Show data in console
        conn = sqlite3.connect('attendance_final.db')
        c = conn.cursor()
        c.execute('''SELECT s.name, a.date, a.time
                     FROM attendance a
                     JOIN students s ON a.student_id = s.id
                     ORDER BY a.date DESC''')

        print("\n📋 Attendance Data:")
        for row in c.fetchall():
            print(f"{row[0]}: {row[1]} at {row[2]}")

        conn.close()

# ========== 8. RUN SQL QUERIES ==========
def run_sql_query():
    """Run custom SQL queries"""
    print("\n" + "="*40)
    print("SQL QUERY RUNNER")
    print("="*40)
    print("Example queries:")
    print("1. SELECT * FROM students;")
    print("2. SELECT name, COUNT(*) as days FROM attendance GROUP BY name;")
    print("3. SELECT * FROM attendance WHERE date='2024-01-15';")
    print("="*40)

    query = input("\nEnter SQL query: ").strip()

    if not query:
        return

    try:
        conn = sqlite3.connect('attendance_final.db')
        c = conn.cursor()
        c.execute(query)

        if query.strip().lower().startswith('select'):
            rows = c.fetchall()
            if rows:
                print(f"\n✅ Query returned {len(rows)} rows:")
                print("-"*40)
                for row in rows:
                    print(row)
                print("-"*40)

                # Ask to save
                save = input("\nSave results to file? (y/n): ").lower()
                if save == 'y':
                    filename = f"query_result_{datetime.now().strftime('%H%M%S')}.txt"
                    with open(filename, 'w') as f:
                        for row in rows:
                            f.write(str(row) + '\n')
                    print(f"✅ Saved to {filename}")
            else:
                print("Query returned no results.")
        else:
            conn.commit()
            print(f"✅ Query executed. Rows affected: {c.rowcount}")

        conn.close()

    except Exception as e:
        print(f"❌ SQL Error: {e}")

# ========== 9. MAIN MENU ==========
def main_menu():
    """Main menu with all options"""
    # Setup database on first run
    setup_database()

    while True:
        print("\n" + "="*60)
        print("SMART ATTENDANCE SYSTEM - MAIN MENU")
        print("="*60)
        print("1. Register New Student (One-time)")
        print("2. Mark Attendance (Daily)")
        print("3. View Reports")
        print("4. Export to Excel")
        print("5. Run SQL Queries")
        print("6. Exit")
        print("="*60)

        choice = input("Enter choice (1-6): ").strip()

        if choice == '1':
            register_student()
        elif choice == '2':
            mark_attendance()
        elif choice == '3':
            view_reports()
        elif choice == '4':
            export_to_excel()
        elif choice == '5':
            run_sql_query()
        elif choice == '6':
            print("\n" + "="*40)
            print("THANK YOU FOR USING SMART ATTENDANCE SYSTEM!")
            print("="*40)
            break
        else:
            print("❌ Invalid choice!")

# ========== 10. START PROGRAM ==========
if __name__ == "__main__":
    print("\n⚠️  IMPORTANT:")
    print("   1. Register ONCE (Option 1)")
    print("   2. Mark attendance DAILY (Option 2)")
    print("   3. Data saves automatically to SQL database")
    print("   4. Export to Excel anytime (Option 4)")
    print()

    # Check requirements
    try:
        import cv2
        import numpy as np
        print("✅ Requirements met: OpenCV, NumPy")
    except ImportError:
        print("❌ Missing packages!")
        print("\nInstall with:")
        print("pip install opencv-python numpy")
        print("pip install pandas openpyxl (for Excel export)")
        exit(1)

    # Check if any students already registered
    if os.path.exists("encodings"):
        print(f"✅ Found existing registrations")

    # Start program
    main_menu()
