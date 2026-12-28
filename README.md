# 🤖 AiAttendance — AI-Powered Attendance Management System

**AiAttendance** is an AI-powered attendance management system built using Python, Streamlit, Machine Learning, Computer Vision, Voice Recognition, and Supabase. It aims to simplify student identification, subject enrollment, and attendance management through AI-based technologies.

The application provides separate interfaces for students and teachers, with face-based student identification, optional voice-based identification, and teacher account authentication.

---

## ✨ Features

### 👨‍🎓 Student Module

- Face-based student login and identification
- Capture face using the device camera
- Register a new student profile
- Optional voice enrollment during registration
- Voice-based student identification
- View enrolled subjects
- Join subjects using a unique subject code
- View personal attendance records

### 👨‍🏫 Teacher Module

- Teacher registration using an invite code
- Teacher login and authentication
- Dedicated teacher dashboard
- Create and manage subjects
- Generate unique subject enrollment codes
- View students enrolled in a subject
- View class statistics
- Monitor attendance information
- Reset teacher password using phone OTP verification

### 🔐 Authentication and Authorization

- Separate authentication flows for students and teachers
- Face-based student identification
- Teacher authentication using login credentials
- Invite-code-based teacher registration
- Password hashing using bcrypt, where configured
- Session-based authentication state management
- Role-based access to student and teacher dashboards
- Phone OTP verification for teacher password recovery

### 🤖 AI-Based Identification

- Face detection using Dlib
- Facial landmark detection
- Face embedding generation
- Student identification using machine learning
- Support for SVM, Logistic Regression, and KNN
- Face-distance-based verification
- Voice embedding generation using Resemblyzer
- Voice similarity-based student identification

---

## 🔑 Authentication System

AiAttendance provides separate authentication workflows for students and teachers.

### Student Authentication

Students can access their dashboard with a bcrypt-verified username and password or with FaceID. New profiles require a unique username, password, and a single-face enrollment image; voice embedding enrollment is optional.

```text
Student Portal
   ├── Username + Password → Verify bcrypt hash ──┐
   └── FaceID → Detect one face → Match classifier ─┤
                                                    ↓
                                           Student Dashboard
```

Student registration stores a face embedding and may also store a voice embedding for the existing voice-attendance workflow. Voice embeddings are not used as a login factor.

### Teacher Authentication

Teachers use their registered credentials to access the teacher dashboard.

```text
Teacher
   ↓
Teacher Login
   ↓
Enter Credentials
   ↓
Verify Credentials
   ↓
Authenticate Teacher
   ↓
Teacher Dashboard
```

### Teacher Registration Using Invite Code

Teacher registration uses an invite code to restrict account creation to authorized users.

```text
Teacher Registration
        ↓
Enter Teacher Details
        ↓
Enter Invite Code
        ↓
Validate Invite Code
        ↓
Create Teacher Account
        ↓
Teacher Login
        ↓
Teacher Dashboard
```

The invite code is intended to prevent unauthorized teacher registration. It should be validated securely, and sensitive codes must not be exposed in public source code.

### Teacher Password Recovery

The application supports a phone OTP-based password recovery flow.

```text
Forgot Password
       ↓
Enter Registered Phone Number
       ↓
Verify Teacher Account
       ↓
Send OTP
       ↓
Verify OTP
       ↓
Set New Password
       ↓
Update Teacher Credentials
```

OTP delivery depends on the configured messaging service.

---

## 🧠 Face Recognition

The face recognition system uses computer vision and machine learning to identify registered students.

### Face Recognition Pipeline

```text
Camera Input
     ↓
Face Detection using Dlib
     ↓
Facial Landmark Detection
     ↓
Face Embedding Generation
     ↓
Compare with Registered Students
     ↓
Machine Learning Prediction
     ↓
Distance-Based Verification
     ↓
Student Identification
```

### How It Works

1. The camera captures the student's face.
2. Dlib detects the face in the image.
3. Facial landmarks are identified.
4. A face recognition model generates a numerical representation called a **face embedding**.
5. The system compares the captured face with registered student data.
6. A trained machine learning classifier helps identify the student.
7. Distance-based verification helps reject uncertain or invalid matches.

The verification threshold is important because a classifier prediction alone does not guarantee that a detected face belongs to a registered student.

---

## 🎙️ Voice Recognition

AiAttendance also supports optional voice-based student identification.

### Voice Recognition Pipeline

```text
Voice Input
     ↓
Audio Processing
     ↓
Voice Embedding Generation
     ↓
Compare with Registered Voice Data
     ↓
Calculate Similarity
     ↓
Student Identification
```

### How It Works

1. The student provides a voice sample.
2. Audio data is processed as required.
3. Resemblyzer generates a voice embedding.
4. The generated embedding is compared with registered voice data.
5. A similarity score helps determine whether the voice matches a registered student.

Voice recognition is an optional identification method. Its availability depends on the configured registration and verification flow.

---

## 🧪 Machine Learning

The project uses Scikit-learn for machine learning-based student identification.

### Algorithms and Components

- **Support Vector Machine (SVM):** Classifies face embeddings into student identities.
- **Logistic Regression:** Provides an alternative classification approach.
- **K-Nearest Neighbors (KNN):** Identifies students based on nearby feature vectors.
- **Face-distance verification:** Helps reject faces that do not sufficiently match registered data.
- **Embedding similarity:** Supports voice-based identification.

The project uses numerical embeddings as input features for identification. The selected classifier and verification thresholds affect recognition accuracy.

---

## 🏫 Subject Management

Teachers can manage their subjects through the teacher dashboard.

### Features

- Create new subjects
- View created subjects
- Generate unique subject codes
- View enrolled students
- Check class-related statistics
- Monitor subject-related attendance information

### Subject Enrollment Workflow

```text
Teacher Creates Subject
          ↓
Generate Subject Code
          ↓
Share Code with Students
          ↓
Student Enters Subject Code
          ↓
Verify Subject Code
          ↓
Enroll Student in Subject
          ↓
Subject Appears in Student Dashboard
```

The subject code connects students to the appropriate subject and helps organize attendance information by class.

---

## 📊 Attendance Management

AiAttendance connects student identification with subject and attendance information stored in Supabase.

### Features

- Retrieve student attendance records
- Display attendance information in the student dashboard
- Associate attendance records with students and subjects
- View class-related statistics
- Monitor attendance information through the teacher dashboard

Attendance information is linked to student and subject data to support subject-wise attendance management.

---

## 🗄️ Database

The application uses **Supabase** as its database backend.

### Database Entities

| Table / Entity | Purpose |
|---|---|
| `students` | Stores student profiles and identification data |
| `teachers` | Stores teacher account information and authentication data |
| `subjects` | Stores subject details and teacher associations |
| `subject_students` | Manages student enrollment in subjects |
| Attendance records | Stores student attendance information |

The exact attendance table name and database columns depend on the configured Supabase schema.

### Student Username Login Migration

Before enabling student username/password registration, run [`migrations/20261024_student_auth.sql`](migrations/20261024_student_auth.sql) in the Supabase SQL Editor. It adds nullable `username` and `password_hash` columns and a case-insensitive unique index. Existing student IDs, enrollments, attendance rows, and biometric embeddings are not changed; existing students can continue using FaceID without setting a password.

### Admin dashboard setup

Admin sign-in is available only at the direct `/admin` route; there is no Admin link on the home screen. The route is hidden from Streamlit navigation, but authentication is still required. The web page has no admin registration form. Only accounts provisioned by the system operator can sign in.

Review and apply [`migrations/20261025_admin_dashboard.sql`](migrations/20261025_admin_dashboard.sql) against the live schema before enabling management. It adds an `admins` table, student/teacher account status fields, the nullable teacher phone field used for recovery, and unique indexes for usernames, enrollments, and attendance session keys. It stops if duplicate usernames, enrollment pairs, or attendance rows already exist; review those rows manually rather than deleting them. If the earlier draft with a single-admin constraint was applied, review and apply [`migrations/20261025_admin_multiuser.sql`](migrations/20261025_admin_multiuser.sql) to allow additional operator-provisioned admins. No migration is applied by the app.

For an environment-based admin login, set `ADMIN_NAME`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD_HASH` in the private `.env` or deployment secrets. Generate the hash interactively with `python -m src.admin.hash_password`; plaintext passwords are not stored. This configured account does not need a row in `admins`. Alternatively, provision database-backed admin rows from a trusted host with `ADMIN_SETUP_TOKEN` using `python -m src.admin.provision`. That command prompts for the token and chosen credentials without putting the token in a URL or shell argument. Never expose these credentials in the web UI or commit them. Admin, teacher, and student passwords are stored as bcrypt hashes in their respective `password_hash` columns.

The app uses its own server-side role sessions, not Supabase Auth JWTs. The admin table has RLS enabled and is intended to be accessed only by a server-side service-role key. Keep that key in server secrets and never expose it to browser code. Existing data table RLS policies have not been changed; inspect them in Supabase before deployment. Full database-enforced per-user policies require migrating these login flows to Supabase Auth or adding narrowly scoped database RPCs.

Student passwords are stored as bcrypt hashes. No student password recovery flow is offered until a verified recovery method is configured.

For authenticated session restoration after a browser refresh, configure a private `STUDENT_SESSION_SECRET` in the app environment or Streamlit secrets. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. The app signs the existing role and user ID query parameters with an expiring token; unsigned IDs alone do not authenticate a user. Without this secret, users can sign in normally, but a new browser session must sign in again.

### Database Relationships

```text
Teachers
   |
   | Create subjects
   ↓
Subjects
   |
   | Student enrollment
   ↓
subject_students
   |
   ↓
Students
   |
   ↓
Attendance Records
```

Face and voice embeddings may be stored with student identification data to support recognition.

---

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| UI Framework | Streamlit |
| Machine Learning | Scikit-learn |
| Classification Algorithms | SVM, Logistic Regression, KNN |
| Computer Vision | Dlib, Face Recognition Models |
| Image Processing | NumPy, Pillow |
| Voice Recognition | Resemblyzer, Librosa |
| Database | Supabase |
| Authentication | Session State, bcrypt |
| Deployment | Streamlit Community Cloud |

---

## 📁 Project Structure

The following is a representative structure. Adjust filenames to match the actual repository.

```text
AiAttendance/
│
├── app.py
├── db.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── services/
│   ├── auth/
│   │   ├── login.py
│   │   └── teacher_auth.py
│   │
│   ├── face_recognition/
│   │   ├── detection.py
│   │   ├── embeddings.py
│   │   └── classifier.py
│   │
│   ├── voice_recognition/
│   │   ├── audio_processing.py
│   │   └── voice_embeddings.py
│   │
│   ├── students/
│   │   └── student_service.py
│   │
│   ├── teachers/
│   │   └── teacher_service.py
│   │
│   ├── subjects/
│   │   └── subject_service.py
│   │
│   └── attendance/
│       └── attendance_service.py
│
├── models/
│   └── trained_model_files
│
├── assets/
│   └── application_assets
│
└── .streamlit/
    └── secrets.toml
```

### Directory Responsibilities

- **`app.py`** — Application entry point and Streamlit interface.
- **`db.py`** — Database operations and Supabase integration.
- **`services/auth/`** — Authentication, teacher registration, invite-code verification, and login logic.
- **`services/face_recognition/`** — Face detection, embedding generation, and classification.
- **`services/voice_recognition/`** — Audio processing and voice embeddings.
- **`services/students/`** — Student registration and student-related operations.
- **`services/teachers/`** — Teacher account and dashboard operations.
- **`services/subjects/`** — Subject creation and enrollment management.
- **`services/attendance/`** — Attendance-related operations.
- **`models/`** — Trained models or related model files, if stored locally.
- **`.streamlit/`** — Streamlit configuration and application secrets.

---

## ⚙️ Installation and Setup

### Prerequisites

- Python installed on your system
- Git
- A Supabase project
- A webcam for face capture
- A microphone if voice-based features are used

### 1. Clone the Repository

```bash
git clone https://github.com/Ankesh454/Ai-Attendance-System.git
cd Ai-Attendance-System
```

### 2. Create a Virtual Environment

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows**

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Dlib and some computer vision or audio packages may require additional system dependencies or a compatible Python version.

### 4. Configure Supabase

Create a Supabase project and configure the database tables required by the application.

For local development, copy `.env.example` to `.env` and fill in its values, or create `.streamlit/secrets.toml`:

```toml
SUPABASE_URL = "your_supabase_project_url"
SUPABASE_KEY = "your_supabase_key"
STUDENT_SESSION_SECRET = "a-long-random-secret"
ADMIN_SETUP_TOKEN = "a-private-admin-provisioning-token"
TEACHER_INVITE_CODE = "a-private-teacher-registration-code"
```

For Streamlit Community Cloud, the local `.env` file is not deployed with the app. Open the app's **Settings → Secrets** and add `SUPABASE_URL` and `SUPABASE_KEY` there using the same TOML format above, then reboot the app. Do not paste the key into source code or browser-side settings. If the app can reach Supabase but admin data fails, configure the server-side service-role key as `SUPABASE_KEY`; student and teacher table access must also be allowed by the corresponding RLS policies.

Use the exact secret names expected by the application's database code. The admin table's RLS requires a server-side service-role key with the current custom-session design; keep it only in server secrets and never expose it to browser code. The home page can render without database secrets, but sign-in and data operations require a configured Supabase project.

**Important:** Never commit real database credentials, privileged API keys, passwords, or OTP credentials to GitHub.

### 5. Run the Application

```bash
source venv/bin/activate
python -m streamlit run app.py
```

Open the local URL displayed in the terminal.

The verified environment uses Python 3.13. Install from the pinned `requirements.txt`; Dlib and PyTorch/Resemblyzer may increase deployment build time and memory use. Test webcam, microphone, and audio model loading in the target deployment environment.

---

## 🔐 Security and Privacy

AiAttendance processes student identity information and may process biometric data. Appropriate security measures are important.

- Store passwords using secure password hashing.
- Validate teacher invite codes securely.
- Protect OTP verification and password recovery workflows.
- Keep database credentials and API keys private.
- Use appropriate Supabase Row Level Security policies.
- Restrict access to student and teacher information.
- Protect stored face and voice embeddings.
- Obtain appropriate consent before collecting biometric information.
- Define suitable data retention and deletion policies.
- Consider face liveness detection and anti-spoofing to reduce fraudulent attendance.

These are recommended safeguards and do not imply that every measure is already implemented.

---

## 🚀 Deployment

AiAttendance can be deployed using Streamlit Community Cloud if the required packages and models are compatible with its runtime environment.

### Deployment Steps

1. Push the project to GitHub.
2. Open Streamlit Community Cloud.
3. Connect the GitHub repository.
4. Select the application entry point.
5. Configure Supabase credentials and other required secrets.
6. Deploy the application.
7. Test authentication, camera access, database connectivity, and recognition functionality.

### Deployment Considerations

- Use compatible Python and package versions.
- Configure secrets through deployment settings.
- Verify webcam permissions in the browser.
- Confirm that database access policies are configured correctly.
- Ensure that required model files are available.
- Consider memory and processing requirements for face recognition.

---

## 🔄 Application Workflow

### Student Login Flow

```text
Student
   ↓
Student Login
   ↓
Face Capture
   ↓
Face Embedding Generation
   ↓
Student Identification
   ↓
Face Verification
   ↓
Student Dashboard
   ↓
View Subjects
   ↓
View Attendance
```

### New Student Registration Flow

```text
Student
   ↓
Student Login
   ↓
Face Not Recognized
   ↓
Register New Profile
   ↓
Enter Student Information
   ↓
Capture Face
   ↓
Optional Voice Enrollment
   ↓
Create Student Profile
```

### Teacher Workflow

```text
Teacher
   ↓
Register Using Invite Code
   ↓
Teacher Login
   ↓
Teacher Dashboard
   ↓
Create or Manage Subjects
   ↓
Generate Subject Code
   ↓
Students Enroll
   ↓
View Enrolled Students
   ↓
Monitor Attendance
```

---

## 🎯 Project Objectives

The main objective of AiAttendance is to automate student identification and simplify classroom attendance management using Artificial Intelligence.

The project combines:

- Computer Vision
- Face Recognition
- Voice Recognition
- Machine Learning
- Authentication and Authorization
- Database Management
- Streamlit Application Development

The system aims to provide a centralized platform for managing student identities, subjects, and attendance information.

---

## 🔮 Future Enhancements

Potential improvements include:

- Real-time attendance marking from classroom photographs
- Improved recognition in low-light environments
- Face liveness detection and anti-spoofing
- Better voice verification in noisy environments
- QR-code-based subject enrollment
- Attendance percentage analytics
- Export attendance reports to CSV or PDF
- Attendance notifications
- Improved false-match detection
- Enhanced security auditing and access controls
- Better scalability for large classrooms

These are potential improvements and may not be part of the current implementation.

---

## 👨‍💻 Author

**Ankesh Kumar**

AiAttendance — An AI-powered attendance management system built with Python, Machine Learning, Computer Vision, Voice Recognition, Streamlit, and Supabase.

- **GitHub:** [Ankesh454](https://github.com/Ankesh454)
- **Repository:** [AiAttendance — AI Attendance System](https://github.com/Ankesh454/Ai-Attendance-System)

---

⭐ If you find this project interesting, consider giving the repository a star on GitHub.
