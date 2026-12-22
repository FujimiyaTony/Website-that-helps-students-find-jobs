# 🎯 QUICK REFERENCE GUIDE - TÓM TẮT NHANH

## 📑 Các tài liệu giải thích

| Tài liệu | Nội dung | Dành cho |
|---------|---------|---------|
| **GIẢI_THÍCH_CODE_CHI_TIẾT.md** | Tổng quan dự án, models, luồng code, modules | Hiểu tổng quát |
| **SƠ_ĐỒ_KIẾN_TRÚC.md** | ER diagram, data flow, database schema | Hình dung kiến trúc |
| **HƯỚNG_DẪN_CODE_EXAMPLES.md** | Code examples, practical usage | Học cách dùng |

---

## 🏛️ KIẾN TRÚC DỰ ÁN - 5 APPS

```
┌─────────────────────────────────────────────────────────────────┐
│              KGU_JOB_PORTAL (Django Project)                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │  ACCOUNTS   │  │    JOBS     │  │ APPLICATIONS│             │
│  │             │  │             │  │             │             │
│  │ - User      │  │ - Job       │  │ - Application│             │
│  │ - Student   │  │ - JobForm   │  │ - SavedJob   │             │
│  │ - Employer  │  │             │  │             │             │
│  │             │  │             │  │             │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
│         │                │                │                     │
│         │                │                │                     │
│         └────────────────┼────────────────┘                     │
│                          ▼                                      │
│              ┌─────────────────────┐                            │
│              │  ADMIN_VIEWS        │                            │
│              │  (kgu_job app)      │                            │
│              │                     │                            │
│              │ - Dashboard         │                            │
│              │ - Manage users      │                            │
│              │ - Manage jobs       │                            │
│              │ - Statistics        │                            │
│              └─────────────────────┘                            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 👥 3 MAIN ROLES

### 1. STUDENT (Sinh viên) 🎓

**Tài khoản:** accounts_user (role='student')  
**Hồ sơ:** accounts_student

**Chức năng:**
- ✓ Tạo & cập nhật hồ sơ (kỹ năng, GPA, CV)
- ✓ Tìm kiếm & xem job
- ✓ Ứng tuyển job
- ✓ Xem danh sách ứng tuyển
- ✓ Lưu job yêu thích

**URL & View:**

| Chức năng | URL | View |
|----------|-----|------|
| Trang chủ | `/` | `home_view` |
| Chi tiết job | `/jobs/<id>/` | `job_detail_view` |
| Ứng tuyển | `/applications/apply/<job_id>/` | `apply_job_view` |
| Danh sách ứng tuyển | `/applications/my-applications/` | `my_applications_view` |
| Hồ sơ | `/accounts/profile/` | `profile_view` |

---

### 2. EMPLOYER (Doanh nghiệp) 🏢

**Tài khoản:** accounts_user (role='employer')  
**Hồ sơ:** accounts_employer

**Chức năng:**
- ✓ Cập nhật hồ sơ công ty
- ✓ Đăng tin tuyển dụng
- ✓ Chỉnh sửa/Xóa tin
- ✓ Xem danh sách ứng viên
- ✓ Cập nhật status ứng tuyển
- ✓ Tìm kiếm ứng viên

**URL & View:**

| Chức năng | URL | View |
|----------|-----|------|
| Quản lý tin | `/employer/jobs/` | `manage_jobs_view` |
| Đăng tin mới | `/jobs/post/` | `post_job_view` |
| Chỉnh sửa tin | `/jobs/<id>/edit/` | `edit_job_view` |
| Danh sách ứng viên | `/applications/job/<job_id>/applications/` | `job_applications_view` |
| Cập nhật status | `/applications/application/<id>/status/` | `update_application_status_view` |
| Tìm ứng viên | `/employer/candidates/` | `search_candidates_view` |
| Hồ sơ | `/accounts/profile/` | `profile_view` |

---

### 3. ADMIN (Quản trị viên) 👨‍💼

**Tài khoản:** accounts_user (role='admin')  
**Hồ sơ:** admin_profile

**Chức năng:**
- ✓ Xem dashboard & thống kê
- ✓ Quản lý tất cả users
- ✓ Khóa/Mở khóa user
- ✓ Duyệt tin tuyển dụng
- ✓ Xem chi tiết sinh viên & công ty
- ✓ Xác minh công ty

**URL & View:**

| Chức năng | URL | View |
|----------|-----|------|
| Dashboard | `/admin-panel/` | `dashboard_view` |
| Quản lý users | `/admin-panel/users/` | `manage_users_view` |
| Khóa user | `/admin-panel/users/<id>/ban/` | `toggle_ban_user_view` |
| Quản lý jobs | `/admin-panel/jobs/` | `manage_jobs_admin_view` |
| Duyệt job | `/admin-panel/jobs/<id>/approve/` | `approve_job_view` |
| Quản lý sinh viên | `/admin-panel/students/` | `manage_students_view` |
| Chi tiết sinh viên | `/admin-panel/students/<id>/` | `student_detail_view` |
| Quản lý công ty | `/admin-panel/employers/` | `manage_employers_view` |
| Chi tiết công ty | `/admin-panel/employers/<id>/` | `employer_detail_view` |
| Xác minh công ty | `/admin-panel/employers/<id>/verify/` | `toggle_verify_employer_view` |
| Thống kê | `/admin-panel/statistics/` | `statistics_view` |

---

## 💾 DATABASE MODELS - QUICK VIEW

### User (Tất cả người dùng)
```
User
├── email (unique) - Dùng để login
├── password (hashed)
├── role (student/employer/admin)
├── is_active, is_verified, is_banned
└── created_at, updated_at
```

### Student (Sinh viên)
```
Student (1-1 with User)
├── full_name, phone, student_id
├── major, graduation_year, gpa
├── skills (CSV text)
├── bio, avatar, cv_file
└── address
```

### Employer (Doanh nghiệp)
```
Employer (1-1 with User)
├── company_name, industry
├── website, phone, address
├── description, logo
├── is_verified, contact_person
└── relationships: Job (1-Many)
```

### Job (Tin tuyển dụng)
```
Job
├── employer_id (FK)
├── title, description, requirements, benefits
├── location, job_type (fulltime/parttime/...)
├── salary_min, salary_max, slots
├── skills_required, deadline
├── status (pending/active/paused/closed)
└── created_at, updated_at
```

### Application (Đơn ứng tuyển)
```
Application
├── student_id (FK)
├── job_id (FK)
├── cover_letter, cv_file
├── status (pending/reviewing/interview/accepted/rejected)
├── applied_at, updated_at, note
└── UNIQUE: (student, job) - Mỗi student ứng tuyển 1 job 1 lần
```

### SavedJob (Tin yêu thích)
```
SavedJob
├── student_id (FK)
├── job_id (FK)
├── saved_at
└── UNIQUE: (student, job)
```

---

## 🔑 KEY DJANGO CONCEPTS DÙNG TRONG DỰ ÁN

### 1. Authentication & Authorization
```python
# Check login
@login_required
def view(request): ...

# Check role
if request.user.role != 'student': ...

# Get user profile
student = request.user.student_profile
employer = request.user.employer_profile
```

### 2. Models & ORM
```python
# One-to-One
user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')

# Foreign Key
employer = models.ForeignKey(Employer, on_delete=models.CASCADE, related_name='jobs')

# Query
jobs = Job.objects.filter(status='active').select_related('employer')
employers = Employer.objects.annotate(job_count=Count('jobs'))
```

### 3. Forms & Validation
```python
# ModelForm
class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['full_name', 'phone', 'gpa', ...]

# Custom validation
def clean(self):
    if p1 != p2:
        raise forms.ValidationError('Không match!')
```

### 4. File Upload
```python
avatar = models.ImageField(upload_to='avatars/')
cv_file = models.FileField(upload_to='cvs/')

# In form: request.FILES.get('cv_file')
```

### 5. Messages Framework
```python
messages.success(request, 'Thành công!')
messages.error(request, 'Lỗi!')
messages.warning(request, 'Cảnh báo!')
```

### 6. URL Routing
```python
path('jobs/<int:pk>/', views.job_detail_view, name='job_detail')
# /jobs/5/ → job_detail_view(request, pk=5)
```

---

## 🔄 COMMON WORKFLOWS

### Workflow 1: Student Registration → Apply Job

```
1. Vào /accounts/register/
   └─ Submit: email, password, role='student', full_name
   
2. register_view() xử lý
   └─ Tạo User (email, password hashed, role)
   └─ Tạo Student profile
   └─ Auto login
   
3. Redirect /
   └─ home_view() hiển thị active jobs
   
4. Click "Ứng tuyển" → /applications/apply/5/
   └─ apply_job_view() xử lý
   └─ Tạo Application (student, job, cover_letter)
   └─ Redirect /applications/my-applications/
   
5. my_applications_view() hiển thị danh sách ứng tuyển
```

---

### Workflow 2: Employer Post Job → Admin Approve

```
1. Vào /employer/jobs/ (employer dashboard)
   └─ Click "Đăng tin mới"
   
2. /jobs/post/
   └─ Fill form: title, description, salary, ...
   └─ post_job_view() tạo Job (status='pending')
   
3. Admin vào /admin-panel/jobs/
   └─ Xem pending jobs
   └─ Click "Duyệt"
   
4. approve_job_view()
   └─ Cập nhật status='active'
   
5. Job xuất hiện /
   └─ Sinh viên có thể ứng tuyển
```

---

### Workflow 3: Employer Review Applicants

```
1. Employer vào /employer/jobs/
   └─ Click job để xem ứng viên
   
2. /applications/job/5/applications/
   └─ job_applications_view() hiển thị danh sách ứng viên
   └─ Xem CV, thư giới thiệu
   
3. Click update status → /applications/application/12/status/
   └─ update_application_status_view()
   └─ Cập nhật: pending → reviewing → interview → accepted/rejected
```

---

## 🛠️ DEVELOPMENT COMMANDS

```bash
# Setup
python manage.py migrate              # Tạo database tables
python manage.py createsuperuser      # Tạo admin account
python manage.py runserver            # Start server (http://127.0.0.1:8000)

# Development
python manage.py makemigrations       # Tạo migration khi thay model
python manage.py migrate              # Apply migrations
python manage.py shell                # Django shell

# Testing
python manage.py test                 # Chạy tests

# Management
python manage.py dumpdata > backup.json     # Backup database
python manage.py loaddata backup.json       # Restore database
```

---

## 🐛 COMMON ERRORS & FIXES

| Error | Nguyên nhân | Cách sửa |
|-------|-----------|---------|
| `User matching query does not exist` | User không tồn tại | Dùng `get_object_or_404()` |
| `IntegrityError: duplicate key` | Unique constraint violated | Check dữ liệu trước khi insert |
| `NoReverseMatch` | URL name không đúng | Check `urls.py` & `name` parameter |
| `AttributeError: 'User' object has no attribute 'student_profile'` | User không có student profile | Check `if hasattr(user, 'student_profile')` |
| `QuerySet has no attribute 'username'` | Dùng email, không username | Dùng `User.USERNAME_FIELD = 'email'` |
| `TemplateDoesNotExist` | Template file không tồn tại | Check path trong `render()` |

---

## 📊 DATABASE RELATIONSHIPS - Visual Map

```
User (1) ──1-1── (1) Student
User (1) ──1-1── (1) Employer
User (1) ──1-1── (1) AdminProfile

Employer (1) ──1-M── (M) Job
Student (1) ──1-M── (M) Application
Job (1) ──1-M── (M) Application

Student (1) ──1-M── (M) SavedJob
Job (1) ──1-M── (M) SavedJob

unique_together: (Student, Job) in Application
unique_together: (Student, Job) in SavedJob
```

---

## ✅ CHECKLIST - Phải hiểu

- [ ] User model custom (email instead username)
- [ ] One-to-One relationship (User ↔ Student/Employer)
- [ ] Foreign Key relationship (Employer → Job)
- [ ] Query optimization (select_related, prefetch_related)
- [ ] Role-based access control (@login_required, role check)
- [ ] Form validation & ModelForm
- [ ] File upload (ImageField, FileField)
- [ ] Message framework (success, error, warning)
- [ ] URL routing & reverse URL
- [ ] Request/Response cycle
- [ ] Template context passing
- [ ] Database migrations

---

## 📚 Để Hiểu Sâu Hơn

1. **Đọc tài liệu chi tiết:**
   - `GIẢI_THÍCH_CODE_CHI_TIẾT.md` - Lý thuyết
   - `SƠ_ĐỒ_KIẾN_TRÚC.md` - Kiến trúc
   - `HƯỚNG_DẪN_CODE_EXAMPLES.md` - Thực hành

2. **Theo dõi code:**
   - Đọc từng view function
   - Hiểu flow từ URL → View → Model → Template
   - Trace database queries

3. **Thử nghiệm:**
   - Tạo tài khoản test
   - Đăng job test
   - Ứng tuyển job test
   - Vào admin xem dữ liệu

4. **Học Django:**
   - https://docs.djangoproject.com/
   - Hiểu ORM queries
   - Hiểu decorator & middleware

---

## 🎯 LEARNING PATH

### Level 1: Cơ Bản (1-2 tuần)
1. Hiểu models & relationships
2. Hiểu user roles & permissions
3. Theo dõi 1 user flow (login → ứng tuyển)

### Level 2: Trung Bình (2-3 tuần)
1. Hiểu tất cả workflows
2. Hiểu views & forms
3. Viết simple feature mới

### Level 3: Nâng Cao (3+ tuần)
1. Optimize queries
2. Thêm features phức tạp
3. Viết tests
4. Deploy

---

## 💡 TIPS KỲ LẠ MẠN

1. **Always use get_object_or_404()**
   ```python
   job = get_object_or_404(Job, pk=pk)  # Trả 404 nếu không tìm thấy
   # Thay vì: job = Job.objects.get(pk=pk)  # Lỗi Exception
   ```

2. **Dùng select_related cho ForeignKey**
   ```python
   jobs = Job.objects.select_related('employer')
   # Giảm từ N queries xuống 1 query
   ```

3. **Kiểm tra login & role trong views**
   ```python
   if request.user.role != 'student':
       messages.error(request, 'Không có quyền!')
       return redirect('home')
   ```

4. **Lưu file upload đúng cách**
   ```python
   cv_file = request.FILES.get('cv_file') or student.cv_file
   # Nếu không upload → dùng file cũ
   ```

5. **Dùng messages framework**
   ```python
   messages.success(request, 'Thành công!')
   # Hiển thị trong template
   ```

---

Chúc bạn học tốt! 🚀

**Nếu có câu hỏi, hãy tham khảo 3 tài liệu chi tiết trên!**
