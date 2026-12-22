# 💻 HƯỚNG DẪN THỰC HÀNH - CODE EXAMPLES & USE CASES

## 1. CUSTOM USER AUTHENTICATION - Chi tiết hoạt động

### A. Tạo User custom (không dùng username)

**File: accounts/models.py**

```python
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin

class UserManager(BaseUserManager):
    """
    Custom manager để tạo User dùng Email thay vì Username
    
    Lợi ích:
    - Email duy nhất (unique)
    - Dễ quản lý (1 email = 1 người)
    - Hỗ trợ reset password qua email
    """
    
    def create_user(self, email, password=None, **extra_fields):
        """Tạo user bình thường"""
        
        # Bước 1: Validate email
        if not email:
            raise ValueError('Email là bắt buộc')
        
        # Bước 2: Normalize email (example@EXAMPLE.COM → example@example.com)
        email = self.normalize_email(email)
        
        # Bước 3: Tạo user object (chưa lưu)
        user = self.model(email=email, **extra_fields)
        # self.model = User class (vì Manager liên kết với User)
        
        # Bước 4: Hash password an toàn
        # KHÔNG LƯU RAW PASSWORD!
        user.set_password(password)
        # Django tự động hash: password = sha256(password + salt)
        
        # Bước 5: Lưu vào database
        user.save(using=self._db)
        
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Tạo superuser (admin) - có tất cả quyền"""
        
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_staff', True)        # Có thể vào Django admin
        extra_fields.setdefault('is_superuser', True)    # Có tất cả quyền
        
        # Gọi create_user để reuse logic
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Model User custom kế thừa từ AbstractBaseUser
    
    AbstractBaseUser cung cấp:
    - password field
    - last_login field
    - is_active field
    - set_password() method
    - check_password() method
    
    PermissionsMixin cung cấp:
    - Groups & permissions
    - is_staff & is_superuser
    """
    
    ROLE_CHOICES = [
        ('student', 'Sinh viên'),
        ('employer', 'Doanh nghiệp'),
        ('admin', 'Admin'),
    ]
    
    email = models.EmailField(unique=True)  # Email duy nhất
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    is_active = models.BooleanField(default=True)       # Tài khoản có hoạt động?
    is_staff = models.BooleanField(default=False)       # Có thể vào admin?
    is_verified = models.BooleanField(default=False)    # Email xác minh?
    is_banned = models.BooleanField(default=False)      # Bị khóa?
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Thông báo Django dùng email để login, không dùng username
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # Không yêu cầu field nào khác để create_superuser
    
    # Gán custom manager
    objects = UserManager()
    
    def __str__(self):
        return self.email


# 📝 CÁC CÁCH DÙNG:

# Tạo user bình thường
user = User.objects.create_user(
    email='student@university.edu',
    password='SecurePassword123',
    role='student'
)
# ✓ Password được hash
# ✓ Email normalized
# ✓ Lưu vào database

# Tạo superuser (admin)
admin = User.objects.create_superuser(
    email='admin@university.edu',
    password='AdminPassword123'
)

# Kiểm tra password
if user.check_password('SecurePassword123'):
    print("Password correct!")
else:
    print("Password incorrect!")

# Lấy user từ email
user = User.objects.get(email='student@university.edu')

# Thay đổi password
user.set_password('NewPassword123')
user.save()
```

---

## 2. RELATED MODELS - OneToOne & ForeignKey

### A. Student Profile (OneToOne)

```python
class Student(models.Model):
    """
    Quan hệ 1-1 với User
    - Mỗi User có 1 Student profile
    - Mỗi Student liên kết 1 User
    """
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,           # Nếu user bị xóa → student cũng xóa
        related_name='student_profile'      # Ngược lại: user.student_profile
    )
    
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)
    student_id = models.CharField(max_length=50, blank=True)
    major = models.CharField(max_length=200, blank=True)
    graduation_year = models.IntegerField(null=True, blank=True)
    gpa = models.DecimalField(
        max_digits=3,
        decimal_places=2,  # Lưu 3 chữ số, 2 chữ thập phân: 3.85
        null=True,
        blank=True
    )
    skills = models.TextField(
        blank=True,
        help_text='Danh sách kỹ năng, phân cách bằng dấu phẩy'
    )
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    cv_file = models.FileField(upload_to='cvs/', blank=True, null=True)
    address = models.CharField(max_length=300, blank=True)
    
    def __str__(self):
        return self.full_name
    
    def get_skills_list(self):
        """Chuyển skills từ string thành list"""
        return [s.strip() for s in self.skills.split(',') if s.strip()]


# 📝 CÁC CÁCH DÙNG:

# Tạo student
user = User.objects.create_user(email='student@uni.edu', password='pass')
student = Student.objects.create(
    user=user,
    full_name='Nguyễn Văn A',
    major='Computer Science',
    gpa=3.8
)

# Truy cập từ Student → User
print(student.user.email)  # 'student@uni.edu'

# Truy cập từ User → Student (qua related_name)
print(user.student_profile.full_name)  # 'Nguyễn Văn A'

# Kiểm tra có student profile không
if hasattr(user, 'student_profile'):
    print("Đây là student")
else:
    print("Không phải student")

# Lấy skills thành list
skills = student.get_skills_list()
# Input: "Python, Django, SQL"
# Output: ["Python", "Django", "SQL"]

# Cập nhật profile
student.gpa = 3.9
student.skills = "Python, Django, FastAPI, React"
student.save()
```

---

### B. Job & Employer (ForeignKey)

```python
class Employer(models.Model):
    """Công ty tuyển dụng"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employer_profile')
    company_name = models.CharField(max_length=200)
    # ... other fields

class Job(models.Model):
    """
    Tin tuyển dụng
    
    Quan hệ Many-to-One:
    - 1 Employer có NHIỀU Jobs
    - 1 Job thuộc 1 Employer
    """
    
    employer = models.ForeignKey(
        Employer,
        on_delete=models.CASCADE,          # Xóa Employer → xóa toàn bộ jobs
        related_name='jobs'                # Ngược lại: employer.jobs.all()
    )
    
    title = models.CharField(max_length=300)
    description = models.TextField()
    requirements = models.TextField(blank=True)
    benefits = models.TextField(blank=True)
    location = models.CharField(max_length=200)
    
    JOB_TYPE_CHOICES = [
        ('fulltime', 'Toàn thời gian'),
        ('parttime', 'Bán thời gian'),
        ('internship', 'Thực tập'),
        ('remote', 'Làm từ xa'),
    ]
    job_type = models.CharField(max_length=20, choices=JOB_TYPE_CHOICES)
    
    salary_min = models.IntegerField(null=True, blank=True)
    salary_max = models.IntegerField(null=True, blank=True)
    slots = models.IntegerField(default=1)  # Số chỗ tuyển
    
    STATUS_CHOICES = [
        ('pending', 'Chờ duyệt'),
        ('active', 'Đang tuyển'),
        ('paused', 'Tạm dừng'),
        ('closed', 'Đã đóng'),
    ]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']  # Sắp xếp mới nhất trước
    
    def __str__(self):
        return f"{self.title} - {self.employer.company_name}"
    
    def get_salary_display(self):
        """Hiển thị mức lương formatted"""
        if self.salary_min and self.salary_max:
            return f"{self.salary_min//1000000} - {self.salary_max//1000000}M"
        elif self.salary_min:
            return f"Từ {self.salary_min//1000000}M"
        return "Thỏa thuận"


# 📝 CÁC CÁCH DÙNG:

# Tạo job
employer = Employer.objects.get(id=1)
job = Job.objects.create(
    employer=employer,
    title='Python Developer',
    description='...',
    salary_min=15000000,  # 15 triệu
    salary_max=25000000,  # 25 triệu
    job_type='fulltime',
    status='pending'  # Chờ admin duyệt
)

# Lấy tất cả jobs của 1 employer
jobs = employer.jobs.all()
jobs = employer.jobs.filter(status='active')
jobs_count = employer.jobs.count()

# Reverse relation
job = Job.objects.get(id=1)
employer = job.employer  # Truy cập employer từ job

# Hiển thị lương
print(job.get_salary_display())  # "15 - 25M"
```

---

## 3. FORM VALIDATION - Django Forms

### A. RegisterForm

```python
from django import forms
from django.contrib.auth.forms import AuthenticationForm

class RegisterForm(forms.ModelForm):
    """
    Form đăng ký account
    - Inherit từ ModelForm → tự động generate từ User model
    """
    
    # Thêm các field không có trong model
    full_name = forms.CharField(
        label='Họ và Tên',
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': 'Nguyễn Văn A',
            'class': 'form-control'  # Bootstrap CSS class
        })
    )
    
    phone = forms.CharField(
        label='Số điện thoại',
        max_length=20,
        widget=forms.TextInput(attrs={
            'placeholder': '(+84) 123 456 789',
            'class': 'form-control'
        })
    )
    
    password1 = forms.CharField(
        label='Mật khẩu',
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'form-control'
        })
    )
    
    password2 = forms.CharField(
        label='Xác nhận mật khẩu',
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'form-control'
        })
    )
    
    class Meta:
        model = User
        fields = ['email', 'role']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'role': forms.HiddenInput(),  # Ẩn field role (đặt trong view)
        }
    
    def clean(self):
        """
        Validation tùy chỉnh
        Gọi sau khi Django validate từng field
        """
        cleaned_data = super().clean()
        
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        
        # ❌ Nếu password không match
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Mật khẩu xác nhận không khớp!')
        
        # ❌ Nếu password quá ngắn
        if p1 and len(p1) < 8:
            raise forms.ValidationError('Mật khẩu phải có ít nhất 8 ký tự!')
        
        return cleaned_data
    
    def save(self, commit=True):
        """
        Override save() để hash password
        (ModelForm.save() không tự động hash password)
        """
        user = super().save(commit=False)
        
        # Lấy password từ cleaned_data và hash
        user.set_password(self.cleaned_data['password1'])
        
        if commit:
            user.save()  # Lưu vào database
        
        return user


# 📝 SỬ DỤNG TRONG VIEW:

def register_view(request):
    if request.method == 'POST':
        # Bind form với POST data
        form = RegisterForm(request.POST)
        
        # Kiểm tra tất cả fields hợp lệ
        if form.is_valid():
            # ✓ Tất cả validation pass
            user = form.save()  # Lưu user (password đã hash)
            
            # Tạo student/employer profile
            if user.role == 'student':
                Student.objects.create(
                    user=user,
                    full_name=form.cleaned_data.get('full_name'),
                    phone=form.cleaned_data.get('phone')
                )
            
            # Login tự động
            login(request, user)
            return redirect('home')
        else:
            # ❌ Có lỗi validation
            print(form.errors)  # {'password1': ['Quá ngắn'], ...}
    else:
        form = RegisterForm()
    
    return render(request, 'accounts/register.html', {'form': form})
```

---

## 4. QUERIES - ORM Examples

### A. Basic Queries

```python
from django.db.models import Q, Count, F

# CREATE
user = User.objects.create_user(email='new@example.com', password='pass')

# READ - Lấy 1 object
user = User.objects.get(email='student@example.com')
user = User.objects.get(pk=1)  # Lấy by primary key
user = User.objects.filter(email='...').first()  # Lấy object đầu

# READ - Lấy nhiều objects
users = User.objects.all()  # Tất cả
students = User.objects.filter(role='student')  # Filter
active_users = User.objects.filter(is_active=True, is_banned=False)  # Multiple filters

# UPDATE
user = User.objects.get(pk=1)
user.is_verified = True
user.save()

# Hoặc update nhiều cùng lúc
User.objects.filter(role='student').update(is_verified=True)
# ⚠️ Lưu ý: update() không gọi save(), không trigger signals

# DELETE
user.delete()
User.objects.filter(role='spam').delete()

# EXISTS - Kiểm tra tồn tại
exists = User.objects.filter(email='...').exists()
count = User.objects.filter(role='student').count()
```

---

### B. Filter Operators

```python
# Exact match (default)
Job.objects.filter(status='active')
Job.objects.filter(status__exact='active')  # Same as above

# Case-insensitive contains
Job.objects.filter(title__icontains='python')  # Matches "Python", "PYTHON", "python"

# Starts/Ends with
Job.objects.filter(title__istartswith='python')
Job.objects.filter(email__iendswith='@example.com')

# Range
Job.objects.filter(salary_min__gte=15000000)  # Greater than or equal
Job.objects.filter(salary_max__lte=25000000)  # Less than or equal
Job.objects.filter(created_at__year=2026)

# IN (match multiple values)
Job.objects.filter(status__in=['active', 'paused'])

# Null checks
Job.objects.filter(cv_file__isnull=False)  # Has CV file
Job.objects.filter(gpa__isnull=True)  # No GPA
```

---

### C. Q Objects - Complex Queries

```python
from django.db.models import Q

# OR query
jobs = Job.objects.filter(
    Q(title__icontains='python') | Q(skills_required__icontains='python')
)
# SQL: WHERE title LIKE '%python%' OR skills_required LIKE '%python%'

# AND query
jobs = Job.objects.filter(
    Q(status='active') & Q(job_type='fulltime')
)

# NOT query
jobs = Job.objects.filter(~Q(status='closed'))
# SQL: WHERE status != 'closed'

# Complex combination
jobs = Job.objects.filter(
    (Q(status='active') | Q(status='paused')) &
    Q(salary_min__gte=10000000)
)
```

---

### D. Relationships & Joins

```python
# SELECT RELATED (for ForeignKey) - Reduces queries
jobs = Job.objects.select_related('employer')
for job in jobs:
    print(job.employer.company_name)  # No extra queries

# PREFETCH RELATED (for reverse relations)
employers = Employer.objects.prefetch_related('jobs')
for employer in employers:
    for job in employer.jobs.all():  # No extra queries
        print(job.title)

# Reverse relation query
job = Job.objects.get(id=1)
applications = job.applications.all()  # Related manager

# Filter through relationships
applications = Application.objects.filter(
    job__employer__company_name='Google'
)
# Find applications for jobs from company "Google"
```

---

### E. Aggregation

```python
from django.db.models import Count, Sum, Avg

# COUNT
total_jobs = Job.objects.count()
active_jobs = Job.objects.filter(status='active').count()

# ANNOTATE - Thêm field tính toán vào mỗi object
employers = Employer.objects.annotate(
    job_count=Count('jobs'),
    total_applicants=Count('jobs__applications')
)

for employer in employers:
    print(f"{employer.company_name}: {employer.job_count} jobs")

# AGGREGATE - Tính toán trên toàn bộ queryset
stats = Job.objects.aggregate(
    total=Count('id'),
    avg_salary_min=Avg('salary_min'),
    avg_salary_max=Avg('salary_max')
)
# Result: {'total': 150, 'avg_salary_min': 12000000, ...}
```

---

## 5. VIEWS - Request Processing

### A. Kiểm tra Quyền trong View

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

# Decorator 1: Kiểm tra login
@login_required(login_url='login')
def my_applications_view(request):
    """Chỉ cho phép authenticated users"""
    student = request.user.student_profile
    applications = student.applications.all()
    return render(request, 'applications/list.html', {'applications': applications})


# Decorator 2: Custom role check
def role_required(allowed_roles):
    """
    Custom decorator kiểm tra role
    Usage: @role_required(['student', 'admin'])
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.user.is_authenticated and request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            return redirect('login')
        return wrapper
    return decorator

@role_required(['employer', 'admin'])
def manage_jobs_view(request):
    """Chỉ cho phép employer & admin"""
    ...


# Inline check
@login_required
def post_job_view(request):
    # Check role
    if request.user.role != 'employer':
        messages.error(request, 'Chỉ employer có thể đăng job')
        return redirect('home')
    
    # Get related object
    employer = get_object_or_404(Employer, user=request.user)
    # Nếu employer không tồn tại → HTTP 404
    
    # ... rest of logic
```

---

### B. Form Processing

```python
@login_required
def apply_job_view(request, job_pk):
    """Ứng tuyển job"""
    
    # GET request - Hiển thị form
    if request.method == 'GET':
        job = get_object_or_404(Job, pk=job_pk)
        return render(request, 'apply.html', {'job': job})
    
    # POST request - Xử lý form
    elif request.method == 'POST':
        job = get_object_or_404(Job, pk=job_pk)
        student = request.user.student_profile
        
        # Kiểm tra logic business
        if Application.objects.filter(student=student, job=job).exists():
            messages.warning(request, 'Đã ứng tuyển!')
            return redirect('job_detail', pk=job_pk)
        
        # Lấy dữ liệu từ form
        cover_letter = request.POST.get('cover_letter', '')
        cv_file = request.FILES.get('cv_file') or student.cv_file
        
        # Tạo object
        application = Application.objects.create(
            student=student,
            job=job,
            cover_letter=cover_letter,
            cv_file=cv_file,
            status='pending'  # Default
        )
        
        # Message & redirect
        messages.success(request, 'Ứng tuyển thành công!')
        return redirect('my_applications')
```

---

### C. Pagination

```python
from django.core.paginator import Paginator

def jobs_list_view(request):
    """Hiển thị jobs với pagination"""
    
    # Lấy tất cả jobs
    jobs = Job.objects.filter(status='active')
    
    # Paginate: 12 jobs per page
    paginator = Paginator(jobs, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'jobs/list.html', {'page_obj': page_obj})


# Template:
# {% for job in page_obj %}
#     <div>{{ job.title }}</div>
# {% endfor %}
#
# {% if page_obj.has_previous %}
#     <a href="?page=1">First</a>
#     <a href="?page={{ page_obj.previous_page_number }}">Previous</a>
# {% endif %}
#
# Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}
#
# {% if page_obj.has_next %}
#     <a href="?page={{ page_obj.next_page_number }}">Next</a>
#     <a href="?page={{ page_obj.paginator.num_pages }}">Last</a>
# {% endif %}
```

---

## 6. MESSAGES FRAMEWORK - User Feedback

```python
from django.contrib import messages

def some_view(request):
    # Success message
    messages.success(request, 'Hành động thành công!')
    
    # Error message
    messages.error(request, 'Có lỗi xảy ra!')
    
    # Warning message
    messages.warning(request, 'Cảnh báo!')
    
    # Info message
    messages.info(request, 'Thông tin!')
    
    # With redirect
    return redirect('somewhere')


# Template:
# {% if messages %}
#     {% for message in messages %}
#         <div class="alert alert-{{ message.tags }}">
#             {{ message }}
#         </div>
#     {% endfor %}
# {% endif %}
```

---

## 7. FILE UPLOADS - Xử lý tải file

```python
# Model
class Student(models.Model):
    avatar = models.ImageField(
        upload_to='avatars/',           # Lưu vào media/avatars/
        blank=True,
        null=True
    )
    cv_file = models.FileField(
        upload_to='cvs/',
        blank=True,
        null=True
    )


# Form
class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['full_name', 'avatar', 'cv_file']
        widgets = {
            'avatar': forms.FileInput(attrs={
                'accept': 'image/*',  # Chỉ ảnh
                'class': 'form-control'
            }),
            'cv_file': forms.FileInput(attrs={
                'accept': '.pdf,.doc,.docx',
                'class': 'form-control'
            })
        }


# View
@login_required
def profile_view(request):
    student = request.user.student_profile
    
    if request.method == 'POST':
        form = StudentProfileForm(
            request.POST,      # Text fields
            request.FILES,     # File fields
            instance=student   # Update existing
        )
        
        if form.is_valid():
            form.save()
            messages.success(request, 'Cập nhật thành công!')
            return redirect('profile')
    else:
        form = StudentProfileForm(instance=student)
    
    return render(request, 'profile.html', {'form': form})


# Template
<form method="post" enctype="multipart/form-data">
    {% csrf_token %}
    <input type="file" name="avatar" accept="image/*" />
    <input type="file" name="cv_file" accept=".pdf,.doc,.docx" />
    <button type="submit">Upload</button>
</form>

# Hiển thị file
<img src="{{ student.avatar.url }}" alt="Avatar" />
<a href="{{ student.cv_file.url }}">Download CV</a>
```

---

## 8. TRANSACTIONS - Đảm bảo tính toàn vẹn dữ liệu

```python
from django.db import transaction

@transaction.atomic
def transfer_money_view(request):
    """
    Atomic = hoặc thành công hết, hoặc fail hết
    Nếu Exception → tất cả thay đổi rollback
    """
    try:
        # Trừ tiền account A
        account_a.balance -= amount
        account_a.save()
        
        # Cộng tiền account B
        account_b.balance += amount
        account_b.save()
        
        # Nếu không error → commit
        return "Success"
    
    except Exception as e:
        # Nếu có error → rollback
        # Cả account_a và account_b không thay đổi
        return "Failed"


# Manual transaction
from django.db import transaction

def create_student_account_view(request):
    """Tạo User + Student cùng lúc"""
    with transaction.atomic():
        user = User.objects.create_user(
            email='student@uni.edu',
            password='pass'
        )
        student = Student.objects.create(
            user=user,
            full_name='Nguyễn Văn A'
        )
        # Nếu error ở dòng student → xóa user
        # Nếu success → save cả hai
```

---

## 9. MIGRATIONS - Database Versioning

```bash
# 1. Tạo migration (khi thay đổi model)
python manage.py makemigrations

# Output:
# Migrations for 'accounts':
#   accounts/migrations/0002_user_is_verified.py
#     - Add field is_verified to user

# 2. Xem migration trước khi apply
python manage.py sqlmigrate accounts 0002

# 3. Apply migrations
python manage.py migrate

# 4. Xem status migration
python manage.py showmigrations

# 5. Rollback (revert) migration
python manage.py migrate accounts 0001

# 6. Xóa tất cả data (development only)
python manage.py flush
```

---

## 10. TESTING - Unit & Integration Tests

```python
from django.test import TestCase, Client
from django.contrib.auth import get_user_model

User = get_user_model()

class UserAuthenticationTest(TestCase):
    """Test user authentication"""
    
    def setUp(self):
        """Chạy trước mỗi test"""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
    
    def test_user_creation(self):
        """Test tạo user"""
        self.assertEqual(self.user.email, 'test@example.com')
        self.assertTrue(self.user.is_active)
    
    def test_password_hashed(self):
        """Test password được hash"""
        self.assertNotEqual(self.user.password, 'testpass123')
        self.assertTrue(self.user.check_password('testpass123'))
    
    def test_login_view(self):
        """Test login view"""
        client = Client()
        response = client.post('/accounts/login/', {
            'username': 'test@example.com',
            'password': 'testpass123'
        })
        self.assertEqual(response.status_code, 302)  # Redirect


class JobApplicationTest(TestCase):
    """Test job application flow"""
    
    def setUp(self):
        # Tạo test data
        self.student_user = User.objects.create_user(
            email='student@example.com',
            password='pass',
            role='student'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            full_name='Test Student'
        )
        
        self.employer_user = User.objects.create_user(
            email='employer@example.com',
            password='pass',
            role='employer'
        )
        self.employer = Employer.objects.create(
            user=self.employer_user,
            company_name='Test Company'
        )
        
        self.job = Job.objects.create(
            employer=self.employer,
            title='Test Job',
            status='active'
        )
    
    def test_apply_job(self):
        """Test ứng tuyển job"""
        application = Application.objects.create(
            student=self.student,
            job=self.job,
            cover_letter='Test letter'
        )
        self.assertEqual(application.status, 'pending')
    
    def test_duplicate_application(self):
        """Test không ứng tuyển 2 lần"""
        Application.objects.create(
            student=self.student,
            job=self.job
        )
        
        # Thử tạo duplicate
        with self.assertRaises(Exception):
            Application.objects.create(
                student=self.student,
                job=self.job
            )
```

---

Tài liệu này cung cấp các ví dụ thực tế từ dự án! 🚀
