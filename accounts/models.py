from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


def parse_skill_names(raw_text):
    names = []
    seen = set()
    for item in (raw_text or '').replace(';', ',').split(','):
        name = ' '.join(item.strip().split())
        key = name.casefold()
        if name and key not in seen:
            names.append(name)
            seen.add(key)
    return names


def sync_skill_tags(instance, raw_text):
    skills = []
    for name in parse_skill_names(raw_text):
        skill = Skill.objects.filter(name__iexact=name).first()
        if skill is None:
            skill = Skill.objects.create(name=name)
        skills.append(skill)
    instance.skill_tags.set(skills)


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email là bắt buộc')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('role') != 'admin':
            raise ValueError('Superuser phải có vai trò admin')
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser phải có is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser phải có is_superuser=True')

        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('student', 'Sinh viên'),
        ('employer', 'Doanh nghiệp'),
        ('admin', 'Admin'),
    ]
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    objects = UserManager()

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.email

    @property
    def is_banned(self):
        """Tài khoản bị khóa = không còn hoạt động (is_active=False)."""
        return not self.is_active

    @property
    def display_name(self):
        """Tên hiển thị: họ tên sinh viên / tên công ty / tên admin; thiếu thì dùng phần đầu email."""
        try:
            if self.role == 'student':
                name = self.student_profile.full_name
            elif self.role == 'employer':
                name = self.employer_profile.company_name
            else:
                name = self.admin_profile.full_name
        except Exception:
            name = ''
        return (name or '').strip() or self.email.split('@')[0]


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'skills'
        ordering = ['name']

    def __str__(self):
        return self.name


class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)
    student_id = models.CharField(max_length=50, blank=True)
    major = models.CharField(max_length=200, blank=True)
    graduation_year = models.IntegerField(null=True, blank=True)
    gpa = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    skills = models.TextField(blank=True, help_text='Danh sách kỹ năng, phân cách bằng dấu phẩy')
    skill_tags = models.ManyToManyField(Skill, blank=True, related_name='students', db_table='student_skills')
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    cv_file = models.FileField(upload_to='cvs/', blank=True, null=True)
    address = models.CharField(max_length=300, blank=True)

    @property
    def cv_filename(self):
        import os
        return os.path.basename(self.cv_file.name) if self.cv_file else ''

    def profile_completion(self, has_online_cv=False):
        """Trả về (phần trăm hoàn thiện, danh sách mục còn thiếu)."""
        checks = [
            ('Họ tên', bool((self.full_name or '').strip())),
            ('Số điện thoại', bool((self.phone or '').strip())),
            ('Mã sinh viên', bool((self.student_id or '').strip())),
            ('Địa chỉ', bool((self.address or '').strip())),
            ('Chuyên ngành', bool((self.major or '').strip())),
            ('Năm tốt nghiệp', self.graduation_year is not None),
            ('GPA', self.gpa is not None),
            ('Kỹ năng', bool((self.skills or '').strip())),
            ('Giới thiệu', bool((self.bio or '').strip())),
            ('Ảnh đại diện', bool(self.avatar)),
            ('CV', bool(self.cv_file) or has_online_cv),
        ]
        missing = [label for label, ok in checks if not ok]
        percent = int(round((len(checks) - len(missing)) * 100 / len(checks)))
        return percent, missing

    class Meta:
        db_table = 'students'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(gpa__isnull=True) | (models.Q(gpa__gte=0) & models.Q(gpa__lte=4)),
                name='student_gpa_between_0_and_4',
            ),
            models.CheckConstraint(
                condition=models.Q(graduation_year__isnull=True) | models.Q(graduation_year__gte=2000),
                name='student_graduation_year_gte_2000',
            ),
        ]

    def __str__(self):
        return self.full_name

    def get_skills_list(self):
        if self.pk:
            tag_names = list(self.skill_tags.values_list('name', flat=True))
            if tag_names:
                return tag_names
        return [s.strip() for s in self.skills.split(',') if s.strip()]


class Employer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employer_profile')
    company_name = models.CharField(max_length=200)
    industry = models.CharField(max_length=200, blank=True)
    website = models.URLField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='logos/', blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    contact_person = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'employers'

    def __str__(self):
        return self.company_name


class AdminProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='admin_profile')
    full_name = models.CharField(max_length=200)

    class Meta:
        db_table = 'admin_profiles'

    def __str__(self):
        return self.full_name


# ===== CV TRỰC TUYẾN =====

class CVProfile(models.Model):
    """Hồ sơ CV trực tuyến của sinh viên"""
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name='cv_profile')
    objective = models.TextField(blank=True, help_text='Mục tiêu nghề nghiệp')
    # Kỹ năng ngoại ngữ
    languages = models.TextField(blank=True, help_text='Ngoại ngữ, JSON dạng [{name, level}]')
    # Sở thích / Hoạt động
    activities = models.TextField(blank=True)
    # Người tham khảo
    references = models.TextField(blank=True)
    # Thời gian tạo/cập nhật
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cvs'

    def __str__(self):
        return f"CV của {self.student.full_name}"

    def get_languages_list(self):
        """Trả về danh sách ngoại ngữ từ chuỗi phân cách bằng dấu phẩy"""
        return [l.strip() for l in self.languages.split(',') if l.strip()]


class CVExperience(models.Model):
    """Kinh nghiệm làm việc trong CV"""
    cv = models.ForeignKey(CVProfile, on_delete=models.CASCADE, related_name='experiences')
    company = models.CharField(max_length=200, verbose_name='Tên công ty / Tổ chức')
    position = models.CharField(max_length=200, verbose_name='Chức vụ / Vị trí')
    start_date = models.DateField(verbose_name='Ngày bắt đầu')
    end_date = models.DateField(null=True, blank=True, verbose_name='Ngày kết thúc')
    is_current = models.BooleanField(default=False, verbose_name='Đang làm việc')
    description = models.TextField(blank=True, verbose_name='Mô tả công việc')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'cv_experiences'
        ordering = ['order', '-start_date']

    def __str__(self):
        return f"{self.position} tại {self.company}"


class CVEducation(models.Model):
    """Học vấn bổ sung trong CV"""
    cv = models.ForeignKey(CVProfile, on_delete=models.CASCADE, related_name='educations')
    school = models.CharField(max_length=200, verbose_name='Trường / Cơ sở đào tạo')
    degree = models.CharField(max_length=200, verbose_name='Bằng cấp / Chứng chỉ')
    field = models.CharField(max_length=200, blank=True, verbose_name='Ngành học')
    start_year = models.IntegerField(verbose_name='Năm bắt đầu')
    end_year = models.IntegerField(null=True, blank=True, verbose_name='Năm kết thúc')
    is_current = models.BooleanField(default=False, verbose_name='Đang học')
    description = models.TextField(blank=True, verbose_name='Mô tả thêm')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'cv_educations'
        ordering = ['order', '-start_year']

    def __str__(self):
        return f"{self.degree} - {self.school}"


class CVCertification(models.Model):
    """Chứng chỉ / Giải thưởng trong CV"""
    cv = models.ForeignKey(CVProfile, on_delete=models.CASCADE, related_name='certifications')
    name = models.CharField(max_length=200, verbose_name='Tên chứng chỉ / Giải thưởng')
    issuer = models.CharField(max_length=200, blank=True, verbose_name='Tổ chức cấp')
    issue_date = models.DateField(null=True, blank=True, verbose_name='Ngày cấp')
    expiry_date = models.DateField(null=True, blank=True, verbose_name='Ngày hết hạn')
    description = models.TextField(blank=True, verbose_name='Mô tả')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'cv_certifications'
        ordering = ['order', '-issue_date']

    def __str__(self):
        return self.name
