# Student Academic Performance & Attendance Management System

A web-based **Student Academic Performance & Attendance Management System** developed as an individual CSE mini project.

The system provides a centralized platform for managing student academic information, attendance, internal marks, semester results, GPA, arrears, and academic performance through role-based access.

---

## 📌 Project Overview

Managing student academic records manually can be time-consuming and difficult to maintain.

The **Student Academic Performance & Attendance Management System** provides a structured web application for handling academic and attendance-related information in one place.

The application is designed with three different user roles:

- **Student**
- **Faculty**
- **Class Coordinator (CC)**

Each role has access to functionality appropriate to its responsibilities.

---

## 🎯 Objectives

- To maintain student academic information in a centralized system.
- To manage student attendance records.
- To manage internal assessment marks.
- To maintain semester results.
- To provide GPA and academic performance information.
- To track arrears.
- To provide role-based access for students, faculty, and class coordinators.
- To generate and manage academic reports.
- To provide a simple web-based interface for academic management.

---

## ✨ Key Features

### 👨‍🎓 Student

- Student dashboard
- Student profile
- Attendance information
- Internal marks
- Semester results
- GPA information
- Academic progress
- Arrears information
- Academic reports

### 👨‍🏫 Faculty

- Faculty dashboard
- Student information
- Attendance management
- Internal marks management
- Subject management
- Student performance information
- Results
- Reports

### 👨‍💼 Class Coordinator (CC)

- Coordinator dashboard
- Student management
- Class attendance
- Main attendance
- Internal test management
- Marks overview
- Results management
- Arrears management
- Academic reports
- Result upload functionality

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python 3 | Application development |
| Flask | Web application framework |
| SQLAlchemy | Database ORM |
| Bootstrap 5 | User interface |
| PyMuPDF | PDF processing |
| openpyxl | Excel file processing |
| python-docx | Word document processing |
| SQLite | Local/demo database |
| MySQL | Optional database configuration |

---

## 🏗️ Application Architecture

```text
Student Academic Performance System
│
├── app/
│   ├── models/
│   │   ├── student.py
│   │   ├── faculty.py
│   │   ├── subject.py
│   │   ├── attendance.py
│   │   ├── internal_marks.py
│   │   ├── internal_test.py
│   │   ├── semester_result.py
│   │   ├── academic_summary.py
│   │   ├── main_attendance.py
│   │   └── user.py
│   │
│   ├── routes/
│   │   ├── auth.py
│   │   ├── student.py
│   │   ├── faculty.py
│   │   └── coordinator.py
│   │
│   ├── services/
│   │   ├── pdf_parser.py
│   │   └── report_generator.py
│   │
│   ├── utils/
│   │   ├── decorators.py
│   │   └── grading.py
│   │
│   ├── static/
│   │   └── css/
│   │
│   ├── templates/
│   │   ├── auth/
│   │   ├── student/
│   │   ├── faculty/
│   │   └── coordinator/
│   │
│   ├── __init__.py
│   └── config.py
│
├── uploads/
├── init_db.py
├── seed.py
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── academic_system_demo.db
```

---

## 🔐 Role-Based Access

| Role | Main Purpose |
|---|---|
| Student | View personal academic information |
| Faculty | Manage academic and attendance-related information |
| Class Coordinator | Manage class-level academic information |

---

## 💾 Database

The application supports a local SQLite database for demonstration purposes.

```text
academic_system_demo.db
```

The application can also be configured to use MySQL.

### SQLite Demo Mode

When `DB_PASSWORD` is empty, the application automatically uses SQLite. This provides a simple way to run and demonstrate the project locally without requiring a MySQL password.

### MySQL Mode

Create the database before initializing the application:

```sql
CREATE DATABASE academic_system;
```

---

# 🚀 Installation & Setup

## 1. Clone the Repository

```bash
git clone https://github.com/VasanthM-33/student-academic-performance-system.git
```

```bash
cd student-academic-performance-system
```

## 2. Create a Virtual Environment

On Windows:

```bash
python -m venv venv
```

Activate it:

```bash
venv\Scripts\activate
```

## 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

## 4. Configure Environment Variables

Configure the `.env` file according to your database setup.

> **Important:** Never upload your real `.env` file or database password to GitHub.

## 5. Initialize the Database

```bash
python init_db.py
```

Then create the sample/demo data:

```bash
python seed.py
```

When using the empty-password SQLite demo mode, the seed script can create the demo database automatically.

## 6. Start the Application

```bash
python run.py
```

Open your browser:

```text
http://127.0.0.1:5000/
```

---

# 🧪 Demo Environment

The project includes sample accounts for demonstrating the different roles.

For security reasons, demo passwords are not published in this README.

The login page provides demo-account information and includes **Use account** buttons that can automatically fill the login form.

---

# 📊 Academic Management

The system organizes academic information into:

- Student information
- Subjects
- Attendance
- Internal tests
- Internal marks
- Semester results
- Academic summaries
- GPA
- Arrears
- Academic performance
- Reports

---

# 📄 File & Report Processing

The project includes services for working with academic documents and reports.

- **PyMuPDF** for PDF processing
- **openpyxl** for Excel file processing
- **python-docx** for Word document processing

---

# 🖥️ User Interface

The frontend is built using:

- HTML templates
- Bootstrap 5
- CSS
- Flask template rendering

The application provides separate interfaces for Student, Faculty, and Class Coordinator.

---

# 🔒 Security & Configuration

Sensitive configuration should be stored in environment variables.

The `.env` file is intentionally excluded from Git.

Never commit:

```text
.env
```

Especially do not commit:

- Real database passwords
- Private credentials
- API keys
- Other sensitive configuration values

---

# 📁 Important Project Files

| File | Purpose |
|---|---|
| `run.py` | Starts the Flask application |
| `init_db.py` | Initializes database tables |
| `seed.py` | Creates sample/demo data |
| `requirements.txt` | Lists Python dependencies |
| `.env.example` | Example environment configuration |
| `.gitignore` | Specifies files ignored by Git |
| `academic_system_demo.db` | Local SQLite demo database |

---

# 🔄 Basic Workflow

```text
User
  │
  ▼
Login
  │
  ▼
Role Verification
  │
  ├───────────────┐
  ▼               ▼
Student        Faculty
  │               │
  │               └── Academic Management
  │
  └── View Academic Information

          │
          ▼
   Class Coordinator
          │
          ▼
   Class-Level Management
          │
          ▼
      Database
```

---

# 📌 Current Project Status

**Status:** Completed local mini-project implementation

The application can be run locally using Python and Flask.

---

# 🔮 Future Enhancements

Possible future improvements include:

- Cloud deployment
- Online database hosting
- Enhanced authentication
- Email notifications
- More detailed analytics
- Interactive performance charts
- Mobile-friendly improvements
- Automated academic alerts
- Additional report formats

---

# 📚 Project Information

**Project Title:**  
Student Academic Performance & Attendance Management System

**Project Type:**  
CSE Mini Project

**Development Type:**  
Individual Project

**Author:**  
Vasanth M

**Repository:**  
https://github.com/VasanthM-33/student-academic-performance-system

---

# 📜 License

This project is developed for academic and educational purposes.

---

## ⭐ Acknowledgement

This project demonstrates the use of Python, Flask, SQLAlchemy, Bootstrap, and document-processing libraries to build a practical academic management web application.
