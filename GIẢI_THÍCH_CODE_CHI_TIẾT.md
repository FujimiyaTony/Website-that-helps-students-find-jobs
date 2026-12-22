# 📚 Giải Thích Chi Tiết Dự Án KGU_Job Portal

## 🎯 I. TỔNG QUAN DỰ ÁN

**KGU_Job** là một ứng dụng web được xây dựng bằng **Django** (Python framework) cho phép:
- **Sinh viên** tìm kiếm việc làm, ứng tuyển, và quản lý hồ sơ
- **Doanh nghiệp** đăng tin tuyển dụng, quản lý ứng viên
- **Admin** quản lý toàn bộ hệ thống

### 💻 Công nghệ sử dụng:
```
Django >= 5.2       - Web framework
Pillow >= 11.0      - Xử lý ảnh
PostgreSQL          - Cơ sở dữ liệu (SQLite cho phát triển)
Gunicorn            - Server production
WhiteNoise          - Phục vụ static files
```

---

## 🗄️ II. CƠ SỞ DỮ LIỆU - DATABASE MODELS

### A. Quan hệ giữa các Model

```
┌─────────────────────────────────────────────────┐
│                     USER                        │
│  (Email, Password, Role, Status)               │
│  - Trường chính để đăng nhập                   │
└────────────┬────────────────────────────────────┘
             │
        ┌────┴────┬──────────────┬──────────────┐
        ▼         ▼              ▼              ▼
    STUDENT  EMPLOYER      ADMIN PROFILE    (và các role khác)
    (Hồ sơ)  (Công ty)     (Quản trị viên)
        │
        │ (1 Student có nhiều)
        ├──► APPLICATION (Đơn ứng tuyển)
        │         ▼
        │    ┌────────────┐
        │    │    JOB     │ ◄────┐
        │    │  (Tin việc)│      │
        │    └────────────┘      │
        │                    Employer
        │                   (1 Employer
        │                  có nhiều Job)
        │
        └──► SAVED_JOB (Lưu tin yêu thích)
             ▼
          JOB (Tin việc)
```

---

### B. Chi Tiết Các Model

#### **1. User Model** (Tài khoản người dùng)
```python
class User(AbstractBaseUser, PermissionsMixin):
    email               # Email duy nhất (dùng để đăng nhập)
    role                # 'student', 'employer', hoặc 'admin'
    is_active           # Tài khoản có hoạt động không?
    is_staff            # Có phải nhân viên không?
    is_verified         # Email đã xác minh chưa?
    is_banned           # Tài khoản bị khóa không?
    created_at          # Ngày tạo
    updated_at          # Ngày cập nhật cuối
```

**Vai trò:**
- Là nền tảng xác thực cho tất cả người dùng
- Mỗi Student, Employer, AdminProfile đều liên kết với User qua OneToOneField

---

#### **2. Student Model** (Hồ sơ sinh viên)
```python
class Student(models.Model):
    user                # Liên kết 1-1 với User
    full_name           # Họ và tên
    phone               # Số điện thoại
    student_id          # Mã sinh viên
    major               # Ngành học (VD: "Công Nghệ Thông Tin")
    graduation_year     # Năm tốt nghiệp
    gpa                 # Điểm GPA (VD: 3.8)
    skills              # Kỹ năng (lưu dạng text, phân cách bằng dấu phẩy)
    bio                 # Tiểu sử/Giới thiệu bản thân
    avatar              # Ảnh đại diện
    cv_file             # File CV (PDF hoặc Word)
    address             # Địa chỉ
```

**Phương thức quan trọng:**
```python
def get_skills_list():
    # Chuyển chuỗi "Python, Django, SQL" thành list ["Python", "Django", "SQL"]
    return [s.strip() for s in self.skills.split(',') if s.strip()]
```

---

#### **3. Employer Model** (Hồ sơ công ty)
```python
class Employer(models.Model):
    user                # Liên kết 1-1 với User
    company_name        # Tên công ty
    industry            # Ngành công nghiệp (VD: "Công Nghệ Phần Mềm")
    website             # Website công ty
    phone               # Số điện thoại
    address             # Địa chỉ công ty
    description         # Mô tả công ty
    logo                # Logo công ty
    is_verified         # Công ty đã được xác minh chưa?
    contact_person      # Người liên hệ
```

---

#### **4. Job Model** (Tin tuyển dụng)
```python
class Job(models.Model):
    employer            # ForeignKey → Employer (1 Employer có nhiều Job)
    title               # Tiêu đề việc làm (VD: "Python Developer")
    description         # Mô tả công việc chi tiết
    requirements        # Yêu cầu ứng viên
    benefits            # Quyền lợi/Phúc lợi
    location            # Địa điểm làm việc
    job_type            # 'fulltime', 'parttime', 'internship', 'remote'
    salary_min          # Lương tối thiểu (đơn vị: VND)
    salary_max          # Lương tối đa
    slots               # Số chỗ tuyển dụng
    skills_required     # Kỹ năng yêu cầu (text)
    deadline            # Hạn chót ứng tuyển
    status              # 'pending'(chờ duyệt), 'active'(đang tuyển), 
                        # 'paused'(tạm dừng), 'closed'(đã đóng)
    created_at          # Ngày tạo
    updated_at          # Ngày cập nhật
```

**Phương thức quan trọng:**
```python
def get_salary_display():
    # Hiển thị lương (chia cho 1 triệu)
    # VD: salary_min=15000000 → "15M"
    if self.salary_min and self.salary_max:
        return f"{self.salary_min//1000000} - {self.salary_max//1000000}M"
    elif self.salary_min:
        return f"Từ {self.salary_min//1000000}M"
    return "Thỏa thuận"
```

---

#### **5. Application Model** (Đơn ứng tuyển)
```python
class Application(models.Model):
    student             # ForeignKey → Student
    job                 # ForeignKey → Job
    cover_letter        # Thư giới thiệu
    cv_file             # CV của ứng viên (upload riêng)
    status              # 'pending', 'reviewing', 'interview', 'accepted', 'rejected'
    applied_at          # Ngày ứng tuyển
    updated_at          # Ngày cập nhật
    note                # Ghi chú từ nhà tuyển dụng
    
    class Meta:
        unique_together = ('student', 'job')  # Mỗi sinh viên chỉ ứng tuyển 1 lần/job
```

---

#### **6. SavedJob Model** (Tin yêu thích)
```python
class SavedJob(models.Model):
    student             # ForeignKey → Student
    job                 # ForeignKey → Job
    saved_at            # Ngày lưu
    
    class Meta:
        unique_together = ('student', 'job')  # Chỉ lưu 1 lần/job
```

---

## 🔄 III. LUỒNG CODE - HOW IT WORKS

### A. Luồng Đăng Ký (Registration Flow)

```
1. Người dùng truy cập /accounts/register/
   ↓
2. Register Form (RegisterForm)
   - Email, Password, Role (student/employer)
   - Nếu role = student: thêm student_id, major
   - Nếu role = employer: thêm company_name, industry
   ↓
3. register_view() xử lý:
   - Validate form
   - Tạo User object (email, role)
   - Hash password: user.set_password(password1)
   - Lưu vào database
   ↓
4. Tạo profile tương ứng:
   - Nếu student → tạo Student object liên kết với User
   - Nếu employer → tạo Employer object liên kết với User
   ↓
5. Tự động login và redirect:
   - Student → /jobs/ (home page)
   - Employer → /employer/jobs/ (quản lý tin)
   - Admin → /admin-panel/ (dashboard)
```

**Code chi tiết:**
```python
def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            # Lưu user
            user = form.save()  # Tạo User object
            role = user.role
            
            # Tạo profile tương ứng
            if role == 'student':
                Student.objects.create(
                    user=user,
                    full_name=full_name,
                    student_id=request.POST.get('student_id', '')
                )
            elif role == 'employer':
                Employer.objects.create(
                    user=user,
                    company_name=company_name
                )
            
            # Login tự động
            login(request, user)
            
            # Redirect theo role
            if role == 'employer':
                return redirect('manage_jobs')
            return redirect('home')
```

---

### B. Luồng Tìm Kiếm Việc Làm (Job Search Flow)

```
1. Người dùng vào trang chủ /
   ↓
2. home_view() thực hiện:
   - Query tất cả Job có status='active'
   - Lấy 12 job mới nhất để hiển thị
   ↓
3. Có filter tìm kiếm:
   - q (query): tìm trong title, skills_required, company_name
   - location: tìm theo vị trí làm việc
   - job_type: lọc theo loại việc (fulltime, parttime, v.v.)
   ↓
4. Hiển thị kết quả:
   - Đếm tổng số job: total_jobs
   - Truyền dữ liệu sang template jobs/home.html
```

**Code:**
```python
def home_view(request):
    jobs = Job.objects.filter(status='active')  # Chỉ lấy job đang tuyển
    
    # Lấy các tham số từ query string (?q=python&location=hanoi&job_type=fulltime)
    query = request.GET.get('q', '')           # Từ khóa tìm kiếm
    location = request.GET.get('location', '')  # Địa điểm
    job_type = request.GET.get('job_type', '')  # Loại việc
    
    # Áp dụng filter
    if query:
        jobs = jobs.filter(
            Q(title__icontains=query) |                    # Tiêu đề chứa
            Q(skills_required__icontains=query) |          # Kỹ năng chứa
            Q(employer__company_name__icontains=query)     # Tên công ty chứa
        )
    if location:
        jobs = jobs.filter(location__icontains=location)
    if job_type:
        jobs = jobs.filter(job_type=job_type)
    
    return render(request, 'jobs/home.html', {
        'jobs': jobs[:12],  # Chỉ lấy 12 job đầu tiên
        'total_jobs': Job.objects.filter(status='active').count()
    })
```

---

### C. Luồng Ứng Tuyển (Application Flow)

```
1. Sinh viên click "Ứng tuyển" trên trang chi tiết job
   ↓
2. Kiểm tra:
   - Người dùng đã đăng nhập?
   - Người dùng là sinh viên?
   - Sinh viên chưa ứng tuyển job này trước đó?
   ↓
3. apply_job_view() xử lý:
   - Lấy Student object của người dùng
   - Lấy Job object
   - Tạo Application object: Application.objects.create(
       student=student,
       job=job,
       cover_letter=form.data['cover_letter'],
       cv_file=request.FILES.get('cv_file')
     )
   ↓
4. Lưu vào database:
   - unique_together constraint: mỗi student chỉ apply 1 lần/job
   - Status mặc định = 'pending'
   ↓
5. Redirect:
   - Sinh viên xem danh sách ứng tuyển tại /applications/my-applications/
```

**Code:**
```python
@login_required
def apply_job_view(request, job_pk):
    # Kiểm tra quyền
    if request.user.role != 'student':
        messages.error(request, 'Chỉ sinh viên mới có thể ứng tuyển.')
        return redirect('job_detail', pk=job_pk)
    
    job = get_object_or_404(Job, pk=job_pk, status='active')
    student = get_object_or_404(Student, user=request.user)
    
    # Kiểm tra đã apply rồi không?
    if Application.objects.filter(student=student, job=job).exists():
        messages.warning(request, 'Bạn đã ứng tuyển vị trí này rồi!')
        return redirect('job_detail', pk=job_pk)
    
    if request.method == 'POST':
        # Tạo Application mới
        Application.objects.create(
            student=student,
            job=job,
            cover_letter=request.POST.get('cover_letter', ''),
            cv_file=request.FILES.get('cv_file') or student.cv_file
        )
        messages.success(request, 'Ứng tuyển thành công!')
        return redirect('my_applications')
    
    return render(request, 'applications/apply.html', {'job': job})
```

---

### D. Luồng Quản Lý Tin Tuyển Dụng (Job Management Flow)

```
1. Nhà tuyển dụng (Employer) click "Đăng tin tuyển dụng"
   ↓
2. post_job_view():
   - Kiểm tra user là employer?
   - Hiển thị JobForm (form đăng tin)
   ↓
3. Nhập dữ liệu:
   - Tiêu đề job
   - Mô tả công việc, yêu cầu, quyền lợi
   - Loại việc, lương, số chỗ tuyển
   - Hạn chót ứng tuyển
   ↓
4. Lưu tin:
   job = form.save(commit=False)
   job.employer = employer  # Gán employer
   job.status = 'pending'   # Chờ admin duyệt
   job.save()
   ↓
5. Status sau đó:
   - Admin duyệt → status = 'active' → hiển thị trên trang chủ
   - Admin từ chối → status = 'closed'
   ↓
6. Employer có thể:
   - Edit tin (chỉnh sửa thông tin)
   - Delete tin (xóa)
   - Xem danh sách ứng viên: /applications/job/<id>/applications/
   - Cập nhật status ứng viên: pending → reviewing → interview → accepted/rejected
```

---

### E. Luồng Admin Dashboard

```
1. Admin truy cập /admin-panel/
   ↓
2. dashboard_view():
   - Đếm tổng users, students, employers, admins
   - Đếm users chưa xác minh, bị khóa
   - Đếm active jobs, pending jobs
   - Đếm công ty, công ty xác minh
   - Đếm tổng ứng tuyển
   ↓
3. Các chức năng admin:
   a) Quản lý Users (/admin-panel/users/):
      - Xem danh sách users
      - Filter theo role
      - Khóa/Mở khóa tài khoản
   
   b) Quản lý Jobs (/admin-panel/jobs/):
      - Xem tất cả tin tuyển dụng
      - Duyệt tin (approve → active / reject → closed)
   
   c) Quản lý Students (/admin-panel/students/):
      - Xem danh sách sinh viên
      - Xem chi tiết: hồ sơ, kỹ năng, ứng tuyển
   
   d) Quản lý Employers (/admin-panel/employers/):
      - Xem danh sách công ty
      - Xác minh công ty (is_verified = True/False)
   
   e) Thống kê (/admin-panel/statistics/):
      - Users mới trong 30 ngày
      - Jobs mới, ứng tuyển mới
      - Phân bổ job theo loại
      - Top employers
```

---

## 📂 IV. CẤU TRÚC MODULES

### A. Accounts App (Quản lý tài khoản)

**Thư mục:** `/accounts/`

```
📁 accounts/
├── models.py          → User, Student, Employer, AdminProfile
├── views.py           → login_view, register_view, profile_view
├── forms.py           → LoginForm, RegisterForm, StudentProfileForm, EmployerProfileForm
├── urls.py            → Routing cho /accounts/
├── admin.py           → Django admin configuration
├── apps.py            → Config ứng dụng
└── migrations/        → Database migration history
```

**Views chính:**
| View | URL | Chức năng |
|------|-----|----------|
| `login_view` | `/accounts/login/` | Đăng nhập |
| `register_view` | `/accounts/register/` | Đăng ký tài khoản |
| `logout_view` | `/accounts/logout/` | Đăng xuất |
| `profile_view` | `/accounts/profile/` | Xem/Chỉnh sửa hồ sơ |

---

### B. Jobs App (Quản lý việc làm)

**Thư mục:** `/jobs/`

```
📁 jobs/
├── models.py          → Job model
├── views.py           → Tất cả logic hiển thị jobs
├── forms.py           → JobForm (form đăng tin)
├── urls.py            → Routing cho jobs
├── admin.py           → Django admin
└── migrations/
```

**Views chính:**
| View | URL | Chức năng |
|------|-----|----------|
| `home_view` | `/` | Trang chủ (danh sách jobs) |
| `job_detail_view` | `/jobs/<id>/` | Chi tiết job |
| `post_job_view` | `/jobs/post/` | Đăng tin mới (employer) |
| `manage_jobs_view` | `/employer/jobs/` | Quản lý tin (employer) |
| `edit_job_view` | `/jobs/<id>/edit/` | Chỉnh sửa tin |
| `delete_job_view` | `/jobs/<id>/delete/` | Xóa tin |
| `search_candidates_view` | `/employer/candidates/` | Tìm ứng viên (employer) |

---

### C. Applications App (Quản lý ứng tuyển)

**Thư mục:** `/applications/`

```
📁 applications/
├── models.py          → Application, SavedJob
├── views.py           → Logic ứng tuyển
├── urls.py            → Routing
├── admin.py           → Django admin
└── migrations/
```

**Views chính:**
| View | URL | Chức năng |
|------|-----|----------|
| `apply_job_view` | `/applications/apply/<job_id>/` | Ứng tuyển job |
| `my_applications_view` | `/applications/my-applications/` | Xem đơn ứng tuyển của mình |
| `job_applications_view` | `/applications/job/<job_id>/applications/` | Xem danh sách ứng viên (employer) |
| `update_application_status_view` | `/applications/application/<id>/status/` | Cập nhật status ứng tuyển |
| `toggle_save_job_view` | `/applications/save/<job_id>/` | Lưu/Bỏ lưu tin |

---

### D. Admin Views (Quản lý hệ thống)

**File:** `/kgu_job/admin_views.py`

```
📁 kgu_job/
├── admin_views.py     → Tất cả view admin
├── settings.py        → Cấu hình Django
├── urls.py            → URL chính của project
├── wsgi.py            → WSGI application
└── asgi.py            → ASGI application (async)
```

**Decorator quan trọng:**
```python
def admin_required(view_func):
    """Kiểm tra xem người dùng có phải admin không"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'admin':
            messages.error(request, 'Không có quyền truy cập')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper
```

**Views chính:**
| View | URL | Chức năng |
|------|-----|----------|
| `dashboard_view` | `/admin-panel/` | Tổng quan hệ thống |
| `manage_users_view` | `/admin-panel/users/` | Quản lý users |
| `toggle_ban_user_view` | `/admin-panel/users/<id>/ban/` | Khóa/Mở khóa user |
| `manage_jobs_admin_view` | `/admin-panel/jobs/` | Quản lý jobs |
| `approve_job_view` | `/admin-panel/jobs/<id>/approve/` | Duyệt/Từ chối job |
| `manage_students_view` | `/admin-panel/students/` | Quản lý sinh viên |
| `manage_employers_view` | `/admin-panel/employers/` | Quản lý công ty |
| `toggle_verify_employer_view` | `/admin-panel/employers/<id>/verify/` | Xác minh công ty |
| `statistics_view` | `/admin-panel/statistics/` | Thống kê |

---

## 🔐 V. HỆ THỐNG QUYỀN & PHÂN QUYỀN (Authorization)

### A. Role-Based Access Control (RBAC)

Dự án sử dụng `role` field trong User model để phân quyền:

```python
ROLE_CHOICES = [
    ('student', 'Sinh viên'),
    ('employer', 'Doanh nghiệp'),
    ('admin', 'Admin'),
]
```

### B. Kiểm tra Quyền trong Views

**Decorator `@login_required`:**
```python
@login_required  # Yêu cầu user phải đăng nhập
def my_applications_view(request):
    ...
```

**Kiểm tra Role:**
```python
@login_required
def post_job_view(request):
    if request.user.role != 'employer':
        messages.error(request, 'Chỉ doanh nghiệp mới có thể đăng tin.')
        return redirect('home')
    ...
```

**Admin Only:**
```python
@admin_required  # Custom decorator
def dashboard_view(request):
    ...
```

---

## 📊 VI. WORKFLOW TRONG THỰC TẾ

### 1️⃣ **SINH VIÊN**

```
Đăng ký account (role=student)
    ↓
Tạo/Chỉnh sửa hồ sơ:
  - Tên, MSSV, Ngành
  - GPA, Kỹ năng
  - CV, Avatar
    ↓
Tìm kiếm việc làm:
  - Vào trang chủ /
  - Filter theo từ khóa, vị trí, loại việc
    ↓
Xem chi tiết job → Ứng tuyển
    ↓
Quản lý ứng tuyển:
  - Xem danh sách ứng tuyển tại /applications/my-applications/
  - Theo dõi trạng thái: pending → reviewing → interview → accepted/rejected
    ↓
Lưu tin yêu thích:
  - Click "Lưu" để lưu vào danh sách yêu thích
```

---

### 2️⃣ **DOANH NGHIỆP**

```
Đăng ký account (role=employer)
    ↓
Cập nhật hồ sơ công ty:
  - Tên công ty, ngành công nghiệp
  - Website, địa chỉ, mô tả
  - Logo, người liên hệ
    ↓
Đăng tin tuyển dụng:
  - Tiêu đề, mô tả công việc
  - Yêu cầu, quyền lợi
  - Mức lương, số chỗ, hạn chót
  - Status = 'pending' (chờ admin duyệt)
    ↓
Admin duyệt tin → Status = 'active' (hiển thị trên trang chủ)
    ↓
Quản lý tin tuyển dụng:
  - Xem danh sách tin tại /employer/jobs/
  - Chỉnh sửa, xóa, tạm dừng tin
    ↓
Xem ứng viên:
  - Vào tin tuyển → Xem danh sách ứng viên
  - Xem CV, thư giới thiệu
    ↓
Cập nhật status ứng viên:
  - pending → reviewing → interview → accepted/rejected
    ↓
Tìm kiếm ứng viên:
  - /employer/candidates/
  - Filter theo ngành, kỹ năng, GPA
```

---

### 3️⃣ **ADMIN**

```
Đăng nhập với tài khoản admin
    ↓
Vào Dashboard: /admin-panel/
  - Xem tổng quan: users, jobs, companies, applications
  - Xem pending jobs cần duyệt
  - Xem users mới
    ↓
Quản lý Users:
  - Xem danh sách, filter theo role
  - Khóa/Mở khóa tài khoản
    ↓
Duyệt Tin Tuyển Dụng:
  - Xem tin chờ duyệt (status='pending')
  - Approve → active
  - Reject → closed
    ↓
Quản lý Sinh Viên:
  - Xem danh sách, hồ sơ chi tiết
  - Xem ứng tuyển của sinh viên
    ↓
Quản lý Công Ty:
  - Xem danh sách, thông tin công ty
  - Xác minh công ty (is_verified)
    ↓
Thống Kê & Báo Cáo:
  - Users mới, jobs mới trong N ngày
  - Phân bổ job theo loại
  - Top employers
```

---

## 🔌 VII. CÁC HÀM QUAN TRỌNG - DEEP DIVE

### A. UserManager - Quản lý tài khoản

```python
class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        """Tạo user bình thường"""
        if not email:
            raise ValueError('Email là bắt buộc')
        
        # Normalize email (chuyển thành lowercase)
        email = self.normalize_email(email)
        
        # Tạo user object
        user = self.model(email=email, **extra_fields)
        
        # Hash password an toàn
        user.set_password(password)  # Django tự động hash password
        
        # Lưu vào database
        user.save(using=self._db)
        
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Tạo superuser (admin)"""
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        
        return self.create_user(email, password, **extra_fields)
```

**Cách dùng:**
```python
# Tạo user bình thường
user = User.objects.create_user(
    email='student@example.com',
    password='password123',
    role='student'
)

# Tạo superuser
user = User.objects.create_superuser(
    email='admin@example.com',
    password='admin123'
)
```

---

### B. Student Model - Xử lý kỹ năng

```python
def get_skills_list():
    """
    Chuyển skills từ chuỗi thành list
    
    VD:
    skills = "Python, Django, SQL"
    get_skills_list() → ["Python", "Django", "SQL"]
    """
    return [s.strip() for s in self.skills.split(',') if s.strip()]
```

**Trong template:**
```html
<!-- Template hiển thị kỹ năng -->
{% for skill in student.get_skills_list %}
    <span class="badge">{{ skill }}</span>
{% endfor %}
```

---

### C. Job Model - Hiển thị lương

```python
def get_salary_display():
    """
    Format hiển thị mức lương cho người dùng
    
    VD:
    - salary_min=15000000, salary_max=25000000 → "15 - 25M"
    - salary_min=15000000 → "Từ 15M"
    - Không có → "Thỏa thuận"
    """
    if self.salary_min and self.salary_max:
        return f"{self.salary_min//1000000} - {self.salary_max//1000000}M"
    elif self.salary_min:
        return f"Từ {self.salary_min//1000000}M"
    return "Thỏa thuận"
```

---

### D. home_view - Tìm kiếm với Q Objects

```python
def home_view(request):
    jobs = Job.objects.filter(status='active')
    
    query = request.GET.get('q', '')
    
    if query:
        # Q objects cho phép kết hợp nhiều điều kiện với OR
        jobs = jobs.filter(
            Q(title__icontains=query) |              # Tiêu đề chứa từ khóa
            Q(skills_required__icontains=query) |    # Hoặc kỹ năng chứa
            Q(employer__company_name__icontains=query)  # Hoặc tên công ty chứa
        )
        # icontains = case-insensitive contains
        # VD: icontains='python' sẽ match 'Python', 'PYTHON', 'python'
    
    return render(request, 'jobs/home.html', {'jobs': jobs})
```

**Cú pháp Q:**
```python
# OR (|)
jobs.filter(Q(title__contains='python') | Q(skills__contains='python'))

# AND (&)
jobs.filter(Q(status='active') & Q(job_type='fulltime'))

# NOT (~)
jobs.filter(~Q(status='closed'))
```

---

### E. apply_job_view - Xử lý ứng tuyển

```python
@login_required
def apply_job_view(request, job_pk):
    # 1. Kiểm tra quyền
    if request.user.role != 'student':
        messages.error(request, 'Chỉ sinh viên mới có thể ứng tuyển.')
        return redirect('job_detail', pk=job_pk)
    
    # 2. Lấy object hoặc 404
    job = get_object_or_404(Job, pk=job_pk, status='active')
    student = get_object_or_404(Student, user=request.user)
    
    # 3. Kiểm tra unique_together constraint
    if Application.objects.filter(student=student, job=job).exists():
        messages.warning(request, 'Bạn đã ứng tuyển rồi!')
        return redirect('job_detail', pk=job_pk)
    
    # 4. POST: Tạo application
    if request.method == 'POST':
        # Nếu upload CV mới, dùng cái đó, nếu không dùng CV cũ
        cv_file = request.FILES.get('cv_file') or student.cv_file
        
        Application.objects.create(
            student=student,
            job=job,
            cover_letter=request.POST.get('cover_letter', ''),
            cv_file=cv_file
        )
        
        messages.success(request, 'Ứng tuyển thành công!')
        return redirect('my_applications')
    
    # 5. GET: Hiển thị form
    return render(request, 'applications/apply.html', {'job': job})
```

---

### F. update_application_status_view - Cập nhật trạng thái

```python
@login_required
def update_application_status_view(request, pk):
    # Kiểm tra quyền: phải là employer và sở hữu job này
    employer = get_object_or_404(Employer, user=request.user)
    application = get_object_or_404(
        Application, 
        pk=pk, 
        job__employer=employer  # Chỉ lấy application của jobs của employer này
    )
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        
        # Kiểm tra status có hợp lệ không
        if new_status in dict(Application.STATUS_CHOICES):
            application.status = new_status
            application.note = request.POST.get('note', '')
            application.save()
            
            messages.success(request, 'Cập nhật thành công!')
    
    return redirect('job_applications', job_pk=application.job.pk)
```

---

### G. manage_employers_view - Annotate & Count

```python
@admin_required
def manage_employers_view(request):
    # Annotate thêm các field tính toán
    employers = Employer.objects.select_related('user').annotate(
        job_count=Count('jobs'),              # Đếm jobs của mỗi employer
        app_count=Count('jobs__applications') # Đếm applications của mỗi job
    ).order_by('-user__created_at')
    
    # Filter
    search = request.GET.get('q', '')
    verified = request.GET.get('verified', '')
    
    if search:
        employers = employers.filter(
            Q(company_name__icontains=search) |
            Q(user__email__icontains=search)
        )
    
    if verified == '1':
        employers = employers.filter(is_verified=True)
    elif verified == '0':
        employers = employers.filter(is_verified=False)
    
    return render(request, 'admin_panel/employers.html', {'employers': employers})
```

**Trong template:**
```html
<!-- Sử dụng annotated fields -->
<td>{{ employer.job_count }}</td>
<td>{{ employer.app_count }}</td>
```

---

## 📡 VIII. REQUEST-RESPONSE CYCLE (Luồng HTTP)

### Ví dụ: Sinh viên ứng tuyển job

```
┌─────────────────────────────────────────────────────────────┐
│ 1. USER ACTION (Client Side)                               │
│ Sinh viên click button "Ứng Tuyển"                         │
└─────────────────────────────────────────────────────────────┘
                    ▼ HTTP POST
┌─────────────────────────────────────────────────────────────┐
│ 2. BROWSER SENDS REQUEST                                   │
│ POST /applications/apply/5/                                │
│ Headers:                                                    │
│   - Cookie: sessionid=abc123...                           │
│ Body:                                                       │
│   - cover_letter: "I'm interested..."                     │
│   - cv_file: <file data>                                  │
└─────────────────────────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. DJANGO ROUTING                                           │
│ URL Pattern Matching:                                       │
│   path('apply/<int:job_pk>/', views.apply_job_view)       │
│   job_pk = 5                                               │
└─────────────────────────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. VIEW PROCESSING                                          │
│ apply_job_view(request, job_pk=5):                         │
│   - Check: request.user.is_authenticated ✓                 │
│   - Check: request.user.role == 'student' ✓                │
│   - Get job from database                                  │
│   - Check if already applied ✓                             │
│   - Create Application object                              │
│   - Save to database                                       │
│   - Create message: "Ứng tuyển thành công!"               │
└─────────────────────────────────────────────────────────────┘
                    ▼ HTTP Response (Redirect)
┌─────────────────────────────────────────────────────────────┐
│ 5. BROWSER RECEIVES RESPONSE                               │
│ Status: 302 Found (Redirect)                               │
│ Location: /applications/my-applications/                  │
│ Set-Cookie: messages=...                                  │
└─────────────────────────────────────────────────────────────┘
                    ▼ HTTP GET
┌─────────────────────────────────────────────────────────────┐
│ 6. BROWSER FOLLOWS REDIRECT                               │
│ GET /applications/my-applications/                         │
│ Cookie: sessionid=abc123...                               │
└─────────────────────────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 7. VIEW PROCESSING                                          │
│ my_applications_view(request):                             │
│   - Get student profile                                    │
│   - Query: student.applications.all()                      │
│   - Render template with applications list                │
└─────────────────────────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 8. RESPONSE SENT TO BROWSER                                │
│ HTML content with:                                         │
│   - Success message: "Ứng tuyển thành công!"              │
│   - List of applications                                   │
│   - New application just created ✓                         │
└─────────────────────────────────────────────────────────────┘
```

---

## 🗄️ IX. DATABASE QUERIES - CÁC TRUY VẤN THƯỜNG DÙNG

### 1. Filter và Select Related (Tối ưu query)

```python
# ❌ BAD: N+1 query problem
jobs = Job.objects.filter(status='active')
for job in jobs:
    print(job.employer.company_name)  # Query riêng cho mỗi job
    # N+1 queries!

# ✅ GOOD: Select Related
jobs = Job.objects.filter(status='active').select_related('employer')
for job in jobs:
    print(job.employer.company_name)  # Không query thêm
    # Chỉ 1 query!
```

---

### 2. Prefetch Related (Cho reverse relations)

```python
# Lấy employer cùng tất cả jobs của họ
employers = Employer.objects.prefetch_related('jobs')

for employer in employers:
    for job in employer.jobs.all():  # Không query thêm
        print(job.title)
```

---

### 3. Filter với Q Objects

```python
from django.db.models import Q

# Tìm job với title hoặc skills chứa 'python'
jobs = Job.objects.filter(
    Q(title__icontains='python') |
    Q(skills_required__icontains='python')
)

# Tìm job fulltime hoặc parttime mà active
jobs = Job.objects.filter(
    (Q(job_type='fulltime') | Q(job_type='parttime')) &
    Q(status='active')
)
```

---

### 4. Aggregation (Tính toán)

```python
from django.db.models import Count, Avg, Sum

# Đếm jobs của một employer
job_count = Job.objects.filter(employer__id=1).count()

# Lấy tổng applications
total_apps = Application.objects.aggregate(
    total=Count('id'),
    pending=Count('id', filter=Q(status='pending')),
    accepted=Count('id', filter=Q(status='accepted'))
)
# Result: {'total': 150, 'pending': 45, 'accepted': 30}

# Annotate (thêm field tính toán)
employers = Employer.objects.annotate(
    job_count=Count('jobs'),
    app_count=Count('jobs__applications')
)
```

---

### 5. Raw SQL (Khi cần query phức tạp)

```python
# Nếu ORM không đủ, có thể dùng raw SQL
from django.db import connection

with connection.cursor() as cursor:
    cursor.execute("""
        SELECT e.company_name, COUNT(j.id) as job_count
        FROM accounts_employer e
        LEFT JOIN jobs_job j ON e.id = j.employer_id
        GROUP BY e.id
        ORDER BY job_count DESC
    """)
    results = cursor.fetchall()
```

---

## 🚀 X. PERFORMANCE OPTIMIZATION

### 1. Database Query Optimization

```python
# ❌ SLOW: Multiple queries
for job in Job.objects.all():
    print(job.employer.company_name)  # Query cho mỗi job

# ✅ FAST: Single query with select_related
for job in Job.objects.select_related('employer'):
    print(job.employer.company_name)

# ❌ SLOW: Reverse relation queries
employer = Employer.objects.get(id=1)
for job in employer.jobs.all():
    print(job.applications.count())  # Query cho mỗi job

# ✅ FAST: Prefetch with Prefetch object
from django.db.models import Prefetch
jobs = Job.objects.prefetch_related(
    Prefetch('applications')
)
```

---

### 2. Pagination (Chia trang)

```python
from django.core.paginator import Paginator

def jobs_list(request):
    jobs = Job.objects.filter(status='active')
    
    paginator = Paginator(jobs, 12)  # 12 jobs per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'jobs/home.html', {'page_obj': page_obj})
```

```html
<!-- Template -->
{% for job in page_obj %}
    <!-- Display job -->
{% endfor %}

<!-- Pagination -->
{% if page_obj.has_previous %}
    <a href="?page=1">First</a>
    <a href="?page={{ page_obj.previous_page_number }}">Previous</a>
{% endif %}

Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}

{% if page_obj.has_next %}
    <a href="?page={{ page_obj.next_page_number }}">Next</a>
    <a href="?page={{ page_obj.paginator.num_pages }}">Last</a>
{% endif %}
```

---

### 3. Caching

```python
from django.views.decorators.cache import cache_page

@cache_page(60 * 5)  # Cache 5 phút
def home_view(request):
    jobs = Job.objects.filter(status='active')
    return render(request, 'jobs/home.html', {'jobs': jobs})
```

---

## 📋 XI. COMMON DJANGO PATTERNS TRONG DỰ ÁN

### 1. Decorator Pattern

```python
# Reusable decorator
def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'admin':
            return redirect('login')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper

# Usage
@admin_required
def dashboard_view(request):
    ...
```

---

### 2. Mixin Pattern (Tái sử dụng logic)

```python
# VD: Custom mixin cho permissions
class RoleRequiredMixin:
    required_role = None
    
    def dispatch(self, request, *args, **kwargs):
        if request.user.role != self.required_role:
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

# Class-based view
class StudentOnlyView(RoleRequiredMixin, View):
    required_role = 'student'
    
    def get(self, request):
        return render(request, 'student_page.html')
```

---

### 3. Manager Pattern

```python
class UserManager(BaseUserManager):
    def create_user(self, email, password):
        user = self.model(email=email)
        user.set_password(password)
        user.save(using=self._db)
        return user

# Usage
User.objects.create_user('email@example.com', 'password')
```

---

## 🎓 XII. KEY LEARNING POINTS

### 1. **Quan hệ Model**
- `OneToOneField`: User ↔ Student (1-1)
- `ForeignKey`: Employer → User (M-1)
- `unique_together`: Đảm bảo unique constraint trên nhiều field

### 2. **Authentication & Authorization**
- `@login_required`: Chỉ cho phép authenticated users
- Custom decorators: `@admin_required`
- Role-based access control

### 3. **Forms & Validation**
- `ModelForm`: Tự động generate form từ model
- Custom validation: `clean()` method
- File upload: `FileField`, `ImageField`

### 4. **Query Optimization**
- `select_related()`: Cho ForeignKey
- `prefetch_related()`: Cho reverse relations
- `annotate()`: Thêm field tính toán

### 5. **Messages Framework**
- `messages.success()`: Thành công
- `messages.error()`: Lỗi
- `messages.warning()`: Cảnh báo

### 6. **Views & Templates**
- Function-based views: Đơn giản, dễ hiểu
- Context passing: Truyền dữ liệu sang template
- Template tags: `{% for %}`, `{% if %}`

---

## 🔗 XIII. MAPP TÓMLẠI URL ROUTING

```
/
├── accounts/
│   ├── login/           → login_view
│   ├── logout/          → logout_view
│   ├── register/        → register_view
│   └── profile/         → profile_view
│
├── (root paths - jobs app)
│   ├── /                → home_view (Trang chủ)
│   ├── jobs/<id>/       → job_detail_view
│   ├── jobs/post/       → post_job_view
│   ├── jobs/<id>/edit/  → edit_job_view
│   ├── jobs/<id>/delete/→ delete_job_view
│   ├── employer/jobs/   → manage_jobs_view
│   └── employer/candidates/ → search_candidates_view
│
├── applications/
│   ├── apply/<job_id>/  → apply_job_view
│   ├── my-applications/ → my_applications_view
│   ├── job/<job_id>/applications/ → job_applications_view
│   ├── application/<id>/status/ → update_application_status_view
│   └── save/<job_id>/   → toggle_save_job_view
│
└── admin-panel/
    ├── /                → dashboard_view
    ├── users/           → manage_users_view
    ├── users/<id>/ban/  → toggle_ban_user_view
    ├── jobs/            → manage_jobs_admin_view
    ├── jobs/<id>/approve/ → approve_job_view
    ├── students/        → manage_students_view
    ├── students/<id>/   → student_detail_view
    ├── employers/       → manage_employers_view
    ├── employers/<id>/  → employer_detail_view
    ├── employers/<id>/verify/ → toggle_verify_employer_view
    └── statistics/      → statistics_view
```

---

Hy vọng tài liệu này giúp bạn hiểu rõ về cấu trúc và hoạt động của dự án! 🎉

Nếu bạn có câu hỏi cụ thể về bất kỳ phần nào, hãy cho tôi biết!
