# 📊 SƠ ĐỒ DATABASE & KIẾN TRÚC DỰ ÁN

## 1. ER DIAGRAM - SƠ ĐỒ MỐI QUAN HỆ DATABASE

```
┌─────────────────────────────────────────────────────────────────┐
│                           USER TABLE                            │
│  (Tất cả người dùng: Student, Employer, Admin)                 │
├─────────────────────────────────────────────────────────────────┤
│ PK: id                                                          │
│ email (UNIQUE)          - Dùng để đăng nhập                    │
│ role (CHOICE)           - 'student', 'employer', 'admin'       │
│ password (HASHED)       - Mật khẩu đã mã hóa                   │
│ is_active (BOOLEAN)     - Tài khoản hoạt động?                │
│ is_staff (BOOLEAN)      - Có phải staff không?                │
│ is_verified (BOOLEAN)   - Email đã xác minh?                  │
│ is_banned (BOOLEAN)     - Bị khóa không?                       │
│ created_at (DATETIME)   - Ngày tạo                             │
│ updated_at (DATETIME)   - Cập nhật lần cuối                    │
└─────────────────────────────────────────────────────────────────┘
                  ▲
    ┌─────────────┼──────────────┬──────────────┐
    │             │              │              │
    │ (1-1)       │ (1-1)        │ (1-1)        │
    ▼             ▼              ▼              ▼

┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   STUDENT    │ │  EMPLOYER    │ │ ADMIN PROF   │
├──────────────┤ ├──────────────┤ ├──────────────┤
│ PK: id       │ │ PK: id       │ │ PK: id       │
│ FK: user_id  │ │ FK: user_id  │ │ FK: user_id  │
│ full_name    │ │ company_name │ │ full_name    │
│ phone        │ │ industry     │ │              │
│ student_id   │ │ website      │ │              │
│ major        │ │ address      │ │              │
│ graduation_y │ │ description  │ │              │
│ gpa          │ │ logo         │ │              │
│ skills (TXT) │ │ is_verified  │ │              │
│ bio          │ │ contact_pers │ │              │
│ avatar (IMG) │ │              │ │              │
│ cv_file (PDF)│ │              │ │              │
│ address      │ │              │ │              │
└──────────────┘ └──────────────┘ └──────────────┘
    │
    │ (1-Many)
    │ Application
    │ SavedJob
    │
    └─────────────┬─────────────────┐
                  │                 │
                  ▼                 ▼


┌────────────────────────────────────────┐
│            JOB TABLE                   │
├────────────────────────────────────────┤
│ PK: id                                 │
│ FK: employer_id → EMPLOYER             │
│ title                                  │
│ description                            │
│ requirements                           │
│ benefits                               │
│ location                               │
│ job_type ('fulltime', 'parttime')      │
│ salary_min, salary_max                 │
│ slots (số chỗ tuyển)                   │
│ skills_required (TXT)                  │
│ deadline                               │
│ status ('pending', 'active', ...)      │
│ created_at, updated_at                 │
└────────────────────────────────────────┘
    │
    │ (1-Many)
    │ Application
    │ SavedJob
    │
    └─────────────┬──────────────┐
                  │              │
                  ▼              ▼

┌────────────────────────────────────┐  ┌──────────────────────┐
│      APPLICATION TABLE             │  │    SAVED_JOB TABLE   │
├────────────────────────────────────┤  ├──────────────────────┤
│ PK: id                             │  │ PK: id               │
│ FK: student_id → STUDENT           │  │ FK: student_id       │
│ FK: job_id → JOB                   │  │ FK: job_id → JOB     │
│ cover_letter                       │  │ saved_at (DATETIME)  │
│ cv_file                            │  │                      │
│ status ('pending', 'reviewing'...) │  │ UNIQUE: (student,job)│
│ applied_at                         │  └──────────────────────┘
│ updated_at                         │
│ note                               │
│ UNIQUE: (student, job)             │ (Mỗi sinh viên chỉ lưu
│                                    │  mỗi job 1 lần)
└────────────────────────────────────┘
```

---

## 2. USER ROLE & PERMISSIONS MATRIX

```
┌─────────────────────────────────────────────────────────────────┐
│                    QUYỀN TRUY CẬP THEO ROLE                    │
├─────────────────────────────────────────────────────────────────┤

┌────────────────────────────────────────────────────────────────┐
│ STUDENT (Sinh viên)                                            │
├────────────────────────────────────────────────────────────────┤
│ ✓ Xem trang chủ & tìm kiếm job                                │
│ ✓ Xem chi tiết job                                            │
│ ✓ Ứng tuyển job                                               │
│ ✓ Xem danh sách ứng tuyển của mình                            │
│ ✓ Lưu/Bỏ lưu job yêu thích                                    │
│ ✓ Cập nhật hồ sơ (tên, kỹ năng, GPA, CV, avatar)             │
│ ✗ Đăng tin tuyển dụng                                         │
│ ✗ Xem danh sách ứng viên                                      │
│ ✗ Truy cập admin panel                                        │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│ EMPLOYER (Doanh nghiệp)                                        │
├────────────────────────────────────────────────────────────────┤
│ ✓ Xem trang chủ & job                                         │
│ ✓ Đăng tin tuyển dụng (chờ duyệt)                            │
│ ✓ Chỉnh sửa & xóa tin tuyển dụng                             │
│ ✓ Xem danh sách ứng viên cho mỗi job                         │
│ ✓ Xem CV, thư giới thiệu của ứng viên                        │
│ ✓ Cập nhật status ứng tuyển (pending → reviewing → ...)      │
│ ✓ Tìm kiếm sinh viên theo kỹ năng, GPA, ngành               │
│ ✓ Cập nhật hồ sơ công ty                                     │
│ ✗ Ứng tuyển job                                              │
│ ✗ Truy cập admin panel                                       │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│ ADMIN (Quản trị viên)                                          │
├────────────────────────────────────────────────────────────────┤
│ ✓ Xem dashboard (thống kê toàn hệ thống)                      │
│ ✓ Quản lý tất cả users (xem, khóa/mở khóa)                   │
│ ✓ Duyệt/Từ chối tin tuyển dụng                               │
│ ✓ Quản lý tất cả jobs                                        │
│ ✓ Xem chi tiết student (hồ sơ, ứng tuyển)                    │
│ ✓ Xem chi tiết employer (công ty, jobs, ứng viên)           │
│ ✓ Xác minh/Hủy xác minh công ty                              │
│ ✓ Xem thống kê & báo cáo                                      │
│ ✓ Tất cả quyền của Student & Employer                        │
└────────────────────────────────────────────────────────────────┘
```

---

## 3. APPLICATION STATE FLOW

### A. Job Status Flow (Trạng thái của tin tuyển dụng)

```
┌─────────────┐
│   PENDING   │ ◄─── Employer đăng tin mới
│ (Chờ duyệt) │
└──────┬──────┘
       │
       │ Admin duyệt ✓
       ▼
┌─────────────┐
│   ACTIVE    │ ◄─── Hiển thị trên trang chủ
│ (Đang tuyển)│     Sinh viên có thể ứng tuyển
└──────┬──────┘
       │
       ├─ Employer tạm dừng ➜ ┌─────────────┐
       │                       │   PAUSED    │
       │                       │(Tạm dừng)   │
       │                       └─────────────┘
       │
       └─ Admin/Employer đóng ➜ ┌─────────────┐
                                 │   CLOSED    │
                                 │ (Đã đóng)   │
                                 └─────────────┘
```

### B. Application Status Flow (Trạng thái ứng tuyển)

```
                          ┌─────────────────────────────┐
                          │ Sinh viên ứng tuyển job    │
                          └──────────────┬──────────────┘
                                         ▼
                          ┌─────────────────────────────┐
                          │        PENDING              │
                          │ (Chờ xem xét)              │
                          │ Employer chưa xem          │
                          └──────────────┬──────────────┘
                                         │
                 ┌───────────────────────┼───────────────────────┐
                 │ Employer review       │                       │
                 ▼                       ▼                       ▼
        ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
        │    REVIEWING     │  │   INTERVIEW      │  │    REJECTED      │
        │ (Đang xem xét)   │  │ (Mời phỏng vấn)  │  │   (Từ chối)      │
        └──────────────────┘  └────────┬─────────┘  └──────────────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │ Interview result │                 │
                    ▼                  ▼                 ▼
           ┌──────────────────┐  ┌──────────────────┐
           │    ACCEPTED      │  │    REJECTED      │
           │  (Đã chấp nhận)  │  │   (Từ chối)      │
           └──────────────────┘  └──────────────────┘
```

---

## 4. DATA FLOW DIAGRAM

### Luồng Ứng Tuyển (Detailed Flow)

```
┌──────────────────────────────────────────────────────────────────┐
│ SINH VIÊN                                                        │
└──────────────────────────────────────────────────────────────────┘
           │
           │ 1. Truy cập / (Home)
           ▼
    ┌──────────────────┐
    │ home_view()      │
    │ - Query active   │
    │   jobs           │
    │ - Filter (q,     │
    │   location,      │
    │   job_type)      │
    └────────┬─────────┘
             │
             │ 2. Click "Ứng tuyển"
             ▼
    ┌──────────────────────────┐
    │ apply_job_view()         │
    │ - Check: user.role?      │
    │ - Check: already applied?│
    │ - Render form            │
    └────────┬─────────────────┘
             │
             │ 3. Fill form & POST
             ▼
    ┌────────────────────────────────────┐
    │ Form Validation                    │
    │ - cover_letter required?           │
    │ - cv_file optional                 │
    └────────┬─────────────────────────────┘
             │
             │ ✓ Valid
             ▼
    ┌────────────────────────────────────┐
    │ Application.objects.create()       │
    │ - student = current_student        │
    │ - job = job_object                 │
    │ - cover_letter = form_data         │
    │ - cv_file = uploaded_file          │
    │ - status = 'pending' (default)     │
    │ - applied_at = now()               │
    └────────┬─────────────────────────────┘
             │
             │ Save to Database
             ▼
    ┌────────────────────────────────────┐
    │ Database INSERT                    │
    │                                    │
    │ applications_application table:    │
    │ id | student_id | job_id | ...     │
    │ 1  |     5      |   12   | ...     │
    └────────┬─────────────────────────────┘
             │
             │ Redirect to /applications/my-applications/
             ▼
    ┌────────────────────────────────────┐
    │ my_applications_view()             │
    │ - Get student.applications.all()   │
    │ - Render template with list        │
    └────────────────────────────────────┘
             │
             │ Display with success message
             ▼
    ┌────────────────────────────────────┐
    │ Browser                            │
    │ - Show: "Ứng tuyển thành công!"   │
    │ - Display: application list        │
    │ - New app status: PENDING          │
    └────────────────────────────────────┘
```

---

## 5. MODELS DEPENDENCY GRAPH

```
┌──────────────────────────┐
│    django.contrib.auth   │
│  AbstractBaseUser        │
│  PermissionsMixin        │
│  BaseUserManager         │
└────────────┬─────────────┘
             │
             │ Extends
             ▼
┌──────────────────────────┐
│      USER MODEL          │
│  (accounts.models)       │
│                          │
│  - email                 │
│  - role                  │
│  - password (hashed)     │
│  - is_active             │
│  - is_banned             │
│  - created_at            │
└────────┬──────────┬──────┬──────┐
         │          │      │      │
         │ (1-1)    │      │      │
         ▼          ▼      ▼      ▼
    STUDENT   EMPLOYER  ADMIN   (other roles)
      │            │
      │            ├─→ (1-Many) JOB
      │            │              │
      │            │              ├─→ (1-Many) APPLICATION
      │            │              │
      │            │              └─→ (1-Many) SAVED_JOB
      │            │
      └────────────┤
                   │
         ┌─────────┘
         │
         ├─→ (1-Many) APPLICATION
         │
         └─→ (1-Many) SAVED_JOB
```

---

## 6. REQUEST FLOW - ARCHITECTURE LAYERS

```
┌────────────────────────────────────────────────────────────────┐
│ 1. HTTP REQUEST LAYER                                          │
├────────────────────────────────────────────────────────────────┤
│ Browser → POST /applications/apply/5/ (via HTML Form)          │
│           GET /jobs/search?q=python&location=hanoi             │
│           Cookies: sessionid, user_pref                        │
└────────────────────────────────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ 2. DJANGO MIDDLEWARE LAYER                                     │
├────────────────────────────────────────────────────────────────┤
│ - SessionMiddleware: Lấy session từ cookie                      │
│ - AuthenticationMiddleware: Attach request.user                │
│ - MessageMiddleware: Handle flash messages                     │
│ - CSRF Middleware: Validate CSRF token                        │
└────────────────────────────────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ 3. URL ROUTING LAYER                                           │
├────────────────────────────────────────────────────────────────┤
│ URL Pattern Matching:                                          │
│ path('apply/<int:job_pk>/', views.apply_job_view)            │
│ → Xác định view function                                      │
│ → Extract parameters (job_pk=5)                              │
└────────────────────────────────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ 4. VIEW LAYER                                                  │
├────────────────────────────────────────────────────────────────┤
│ apply_job_view(request, job_pk=5)                             │
│ - Check @login_required                                        │
│ - Check role authorization                                     │
│ - Validate business logic                                      │
│ - Call model methods                                           │
│ - Prepare context data                                         │
│ - Call template renderer                                       │
└────────────────────────────────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ 5. MODEL LAYER (Database)                                      │
├────────────────────────────────────────────────────────────────┤
│ Queries:                                                       │
│ - job = Job.objects.get(pk=5)                                 │
│ - student = request.user.student_profile                      │
│ - Application.objects.create(...)                             │
│ - job.applications.filter(student=student)                    │
│                                                                │
│ Database Operations:                                           │
│ INSERT INTO applications (student_id, job_id, ...)            │
│ SELECT * FROM jobs WHERE id=5                                 │
└────────────────────────────────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ 6. TEMPLATE RENDERING LAYER                                    │
├────────────────────────────────────────────────────────────────┤
│ render(request, 'applications/apply.html', context)            │
│ - Load template                                                │
│ - Inject context variables                                     │
│ - Process template tags & filters                              │
│ - Generate HTML                                                │
└────────────────────────────────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ 7. HTTP RESPONSE LAYER                                         │
├────────────────────────────────────────────────────────────────┤
│ Browser ← HTTP 200 OK + HTML Content + Messages + Cookies     │
│           Set-Cookie: sessionid=new_session                   │
└────────────────────────────────────────────────────────────────┘
```

---

## 7. DATABASE SCHEMA (SQL)

```sql
-- USERS TABLE
CREATE TABLE accounts_user (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'student',
    is_active BOOLEAN DEFAULT TRUE,
    is_staff BOOLEAN DEFAULT FALSE,
    is_verified BOOLEAN DEFAULT FALSE,
    is_banned BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP AUTO_INCREMENT_DEFAULT,
    updated_at TIMESTAMP AUTO_INCREMENT_ON_UPDATE
);

-- STUDENTS TABLE
CREATE TABLE accounts_student (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    full_name VARCHAR(200),
    phone VARCHAR(20),
    student_id VARCHAR(50),
    major VARCHAR(200),
    graduation_year INTEGER,
    gpa DECIMAL(3,2),
    skills TEXT,
    bio TEXT,
    avatar VARCHAR(255),
    cv_file VARCHAR(255),
    address VARCHAR(300),
    FOREIGN KEY (user_id) REFERENCES accounts_user(id) ON DELETE CASCADE
);

-- EMPLOYERS TABLE
CREATE TABLE accounts_employer (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    company_name VARCHAR(200),
    industry VARCHAR(200),
    website VARCHAR(255),
    phone VARCHAR(20),
    address VARCHAR(300),
    description TEXT,
    logo VARCHAR(255),
    is_verified BOOLEAN DEFAULT FALSE,
    contact_person VARCHAR(200),
    FOREIGN KEY (user_id) REFERENCES accounts_user(id) ON DELETE CASCADE
);

-- JOBS TABLE
CREATE TABLE jobs_job (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    employer_id INTEGER NOT NULL,
    title VARCHAR(300),
    description TEXT,
    requirements TEXT,
    benefits TEXT,
    location VARCHAR(200),
    job_type VARCHAR(20),
    salary_min INTEGER,
    salary_max INTEGER,
    slots INTEGER DEFAULT 1,
    skills_required TEXT,
    deadline DATE,
    status VARCHAR(10) DEFAULT 'pending',
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    FOREIGN KEY (employer_id) REFERENCES accounts_employer(id) ON DELETE CASCADE,
    INDEX (status),
    INDEX (employer_id)
);

-- APPLICATIONS TABLE
CREATE TABLE applications_application (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    student_id INTEGER NOT NULL,
    job_id INTEGER NOT NULL,
    cover_letter TEXT,
    cv_file VARCHAR(255),
    status VARCHAR(15) DEFAULT 'pending',
    applied_at TIMESTAMP,
    updated_at TIMESTAMP,
    note TEXT,
    FOREIGN KEY (student_id) REFERENCES accounts_student(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs_job(id) ON DELETE CASCADE,
    UNIQUE KEY (student_id, job_id),
    INDEX (status)
);

-- SAVED JOBS TABLE
CREATE TABLE applications_savedjob (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    student_id INTEGER NOT NULL,
    job_id INTEGER NOT NULL,
    saved_at TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES accounts_student(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs_job(id) ON DELETE CASCADE,
    UNIQUE KEY (student_id, job_id)
);
```

---

## 8. PERFORMANCE METRICS & OPTIMIZATION

```
┌─────────────────────────────────────────────────────────────┐
│ TYPICAL QUERIES & PERFORMANCE                              │
├─────────────────────────────────────────────────────────────┤

1. Trang chủ - home_view():
   SELECT job FROM jobs_job WHERE status='active'
   LIMIT 12
   ⏱ ~5-10ms (with index on status)

2. Chi tiết job - job_detail_view():
   SELECT job FROM jobs_job WHERE id=<id>
   SELECT employer FROM accounts_employer WHERE id=<employer_id>
   SELECT applications FROM applications_application WHERE job_id=<id>
   ⏱ ~15-20ms (3 queries, use select_related to reduce to 1)

3. Danh sách ứng tuyển - my_applications_view():
   SELECT applications FROM applications_application WHERE student_id=<id>
   (Could be N+1 if accessing job.employer for each app)
   ⏱ ~50-100ms (without optimization)
   ⏱ ~10-15ms (with select_related)

4. Dashboard - admin:
   Multiple COUNT queries
   ⏱ ~100-200ms total

OPTIMIZATION TIPS:
- Use select_related() for ForeignKey
- Use prefetch_related() for reverse relations
- Add database indexes on frequently queried fields
- Implement pagination (12 items per page vs all)
- Cache static queries (jobs list)
```

---

## 9. AUTHENTICATION FLOW

```
┌─────────────────────────────────────────────────────────────┐
│ SIGN UP FLOW                                                │
├─────────────────────────────────────────────────────────────┤

1. User visits /accounts/register/
   ↓
2. Form submission:
   {
     "email": "student@example.com",
     "password1": "securepass123",
     "password2": "securepass123",
     "role": "student",
     "full_name": "Nguyễn Văn A",
     "student_id": "21IT123",
     "major": "Information Technology"
   }
   ↓
3. RegisterForm validation:
   - Email format valid?
   - Passwords match?
   - Password length >= 8?
   - Email unique?
   ↓
4. Save User:
   user = User.objects.create_user(
       email="student@example.com",
       password="securepass123"  # auto hashed
   )
   ↓
5. Create Student profile:
   Student.objects.create(
       user=user,
       full_name="Nguyễn Văn A",
       student_id="21IT123",
       major="Information Technology"
   )
   ↓
6. Auto login:
   login(request, user)
   ↓
7. Redirect to home

┌─────────────────────────────────────────────────────────────┐
│ LOGIN FLOW                                                  │
├─────────────────────────────────────────────────────────────┤

1. User visits /accounts/login/
   ↓
2. Form submission:
   {
     "username": "student@example.com",  # Using email as username
     "password": "securepass123"
   }
   ↓
3. Authenticate:
   user = authenticate(
       email="student@example.com",
       password="securepass123"
   )
   ↓
4. Check:
   - User exists?
   - Password correct? (Django compares hash)
   - Account not banned?
   ↓
5. Create session:
   login(request, user)
   - Create session record in database
   - Set sessionid cookie
   ↓
6. Redirect based on role:
   if user.role == 'admin':
       redirect('admin_dashboard')
   elif user.role == 'employer':
       redirect('manage_jobs')
   else:
       redirect('home')
```

---

Tài liệu này cung cấp cái nhìn toàn diện về kiến trúc dự án! 📚
