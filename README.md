# Smart Attendance System

Face-recognition attendance system that marks students present automatically through a webcam.
Records are stored in a SQL database and can be exported to Excel.

**Python · OpenCV · SQLite · pandas · NumPy**

## Features

- **Student registration.** Captures face photos through the webcam and stores each student's details and face template permanently.
- **Automatic attendance.** Detects and recognizes faces live, marking each student once per day with a confidence score.
- **SQL database.** SQLite with `students` and `attendance` tables linked by a foreign key, using parameterized queries.
- **Reports.** Today's attendance and the full list of registered students, right in the terminal.
- **Excel export.** One-click export of the attendance history to a timestamped `.xlsx` file.
- **SQL query runner.** Run your own queries against the database (for example, days attended per student).

## How it works

```
Register:  webcam → Haar cascade face detection → crop → 100×100 grayscale template → saved (SQLite + file)
Attendance: webcam → detect faces → template → compare to every registered student → best match under threshold → log to SQLite
```

1. **Face detection.** OpenCV's Haar cascade classifier finds faces in each frame.
2. **Face encoding.** Each face is resized to 100×100, converted to grayscale and normalized to 0–1, giving a 10,000-value template.
   At registration two photos are averaged into one template per student.
3. **Matching.** A live face is compared to every stored template by mean absolute pixel difference.
   The closest match under the threshold (0.25) is accepted, and the difference is turned into a confidence score.
4. **Logging.** The first match of the day for each student is written to the `attendance` table, so there are no duplicates.

## Database schema

```sql
students   (id, name, roll UNIQUE, class, registered_date)
attendance (id, student_id → students.id, date, time, confidence)
```

## Getting started

```bash
git clone https://github.com/yakasiririthvik-a11y/smart-attendance-system.git
cd smart-attendance-system
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python attendance.py
```

Then choose from the menu:

```
1. Register New Student (One-time)
2. Mark Attendance (Daily)
3. View Reports
4. Export to Excel
5. Run SQL Queries
6. Exit
```

## Privacy

Face photos (`students/`), templates (`encodings/`) and the database (`*.db`) are created locally when you run the app.
They're excluded from version control in `.gitignore`, so no personal data is ever uploaded.

## Limitations and next steps

- **Template matching is sensitive to lighting, angle and distance.** Replacing raw pixel templates with deep face embeddings
  (for example the `face_recognition` library or a FaceNet model) would make recognition much more robust.
- **No liveness check.** A printed photo of a registered student could be recognized.
- Next ideas: a web dashboard for teachers, attendance percentage per student, and CSV import for class rosters.

## License

MIT
