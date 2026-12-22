from datetime import date
from pathlib import Path

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import (
    CVCertification,
    CVEducation,
    CVExperience,
    CVProfile,
    Employer,
    Student,
    User,
    sync_skill_tags,
)


INPUT_CLASS = 'input-modern'
TEXTAREA_CLASS = 'input-modern'
MAX_CV_SIZE = 5 * 1024 * 1024
ALLOWED_CV_EXTENSIONS = {'.pdf', '.doc', '.docx'}


class LoginForm(AuthenticationForm):
    username = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'placeholder': 'your@email.com',
            'class': 'form-input',
            'id': 'id_username',
            'autofocus': True,
            'style': 'padding-left: 3rem;',
        })
    )
    password = forms.CharField(
        label='Mật khẩu',
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'form-input',
            'id': 'password-input',
            'style': 'padding-left: 3rem;',
        })
    )


class RegisterForm(forms.ModelForm):
    PUBLIC_ROLE_CHOICES = [
        ('student', 'Sinh viên'),
        ('employer', 'Doanh nghiệp'),
    ]

    role = forms.ChoiceField(
        choices=PUBLIC_ROLE_CHOICES,
        widget=forms.HiddenInput(),
    )
    full_name = forms.CharField(
        label='Họ và Tên',
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': 'Nguyễn Văn A',
            'class': INPUT_CLASS,
            'style': 'padding-left: 3rem;',
        })
    )
    phone = forms.CharField(
        label='Số điện thoại',
        max_length=20,
        widget=forms.TextInput(attrs={
            'placeholder': '(+84) 123 456 789',
            'class': INPUT_CLASS,
            'style': 'padding-left: 3rem;',
        })
    )
    company_name = forms.CharField(
        label='Tên doanh nghiệp',
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Công ty TNHH KGU Tech',
            'class': INPUT_CLASS,
        }),
    )
    industry = forms.CharField(
        label='Lĩnh vực hoạt động',
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Công nghệ thông tin',
            'class': INPUT_CLASS,
        }),
    )
    address = forms.CharField(
        label='Địa chỉ doanh nghiệp',
        max_length=300,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Rạch Giá, Kiên Giang',
            'class': INPUT_CLASS,
        }),
    )
    password1 = forms.CharField(
        label='Mật khẩu',
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': INPUT_CLASS,
            'style': 'padding-left: 3rem;',
        })
    )
    password2 = forms.CharField(
        label='Xác nhận mật khẩu',
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': INPUT_CLASS,
            'style': 'padding-left: 3rem;',
        })
    )

    class Meta:
        model = User
        fields = ['email', 'role']
        widgets = {
            'email': forms.EmailInput(attrs={
                'placeholder': 'your@email.com',
                'class': INPUT_CLASS,
                'style': 'padding-left: 3rem;',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Giao diện đăng ký tự định kiểu bằng lớp rg-input; autocomplete đúng từng ô
        # để trình duyệt không điền nhầm (ví dụ email vào ô khác).
        autocomplete = {
            'full_name': 'name', 'email': 'email', 'phone': 'tel',
            'company_name': 'organization', 'industry': 'off', 'address': 'street-address',
            'password1': 'new-password', 'password2': 'new-password',
        }
        for name, field in self.fields.items():
            if name == 'role':
                continue
            field.widget.attrs.pop('style', None)
            field.widget.attrs['class'] = 'rg-input'
            field.widget.attrs['autocomplete'] = autocomplete.get(name, 'off')

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('Mật khẩu xác nhận không khớp!')
        if password1:
            try:
                validate_password(password1)
            except ValidationError as exc:
                self.add_error('password1', exc)

        if cleaned_data.get('role') == 'employer' and not cleaned_data.get('company_name'):
            self.add_error('company_name', 'Vui lòng nhập tên doanh nghiệp.')

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'full_name', 'phone', 'student_id', 'major', 'graduation_year',
            'gpa', 'skills', 'bio', 'avatar', 'cv_file', 'address',
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': INPUT_CLASS}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASS}),
            'student_id': forms.TextInput(attrs={'class': INPUT_CLASS}),
            'major': forms.TextInput(attrs={'class': INPUT_CLASS}),
            'graduation_year': forms.NumberInput(attrs={'class': INPUT_CLASS}),
            'gpa': forms.NumberInput(attrs={'class': INPUT_CLASS, 'step': '0.01', 'min': 0, 'max': 4}),
            'skills': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Python, Django, JavaScript, ...'}),
            'bio': forms.Textarea(attrs={'class': TEXTAREA_CLASS, 'rows': 4}),
            'address': forms.TextInput(attrs={'class': INPUT_CLASS}),
        }

    def clean_gpa(self):
        gpa = self.cleaned_data.get('gpa')
        if gpa is not None and (gpa < 0 or gpa > 4):
            raise forms.ValidationError('GPA phải nằm trong khoảng 0 đến 4.')
        return gpa

    def clean_graduation_year(self):
        graduation_year = self.cleaned_data.get('graduation_year')
        current_year = date.today().year
        if graduation_year and (graduation_year < 2000 or graduation_year > current_year + 10):
            raise forms.ValidationError('Năm tốt nghiệp không hợp lệ.')
        return graduation_year

    def clean_cv_file(self):
        cv_file = self.cleaned_data.get('cv_file')
        if not cv_file:
            return cv_file

        extension = Path(cv_file.name).suffix.lower()
        if extension not in ALLOWED_CV_EXTENSIONS:
            raise forms.ValidationError('CV chỉ hỗ trợ file PDF, DOC hoặc DOCX.')
        if cv_file.size > MAX_CV_SIZE:
            raise forms.ValidationError('CV không được vượt quá 5MB.')
        return cv_file

    def save(self, commit=True):
        student = super().save(commit=commit)
        if commit:
            sync_skill_tags(student, student.skills)
        return student


class EmployerProfileForm(forms.ModelForm):
    class Meta:
        model = Employer
        fields = ['company_name', 'industry', 'website', 'phone', 'address', 'description', 'logo', 'contact_person']
        widgets = {
            'company_name': forms.TextInput(attrs={'class': INPUT_CLASS}),
            'industry': forms.TextInput(attrs={'class': INPUT_CLASS}),
            'website': forms.URLInput(attrs={'class': INPUT_CLASS}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASS}),
            'address': forms.TextInput(attrs={'class': INPUT_CLASS}),
            'description': forms.Textarea(attrs={'class': TEXTAREA_CLASS, 'rows': 4}),
            'contact_person': forms.TextInput(attrs={'class': INPUT_CLASS}),
            # Ô chọn logo nằm ở cột trái, ngoài thẻ <form> -> gắn vào form theo id
            'logo': forms.FileInput(attrs={'form': 'employer-profile-form', 'accept': 'image/*'}),
        }


class CVProfileForm(forms.ModelForm):
    class Meta:
        model = CVProfile
        fields = ['objective', 'languages', 'activities', 'references']
        widgets = {
            'objective': forms.Textarea(attrs={
                'class': TEXTAREA_CLASS,
                'rows': 3,
                'placeholder': 'Mô tả ngắn gọn mục tiêu nghề nghiệp của bạn...',
            }),
            'languages': forms.TextInput(attrs={
                'class': INPUT_CLASS,
                'placeholder': 'Ví dụ: Tiếng Anh (B2), Tiếng Nhật (N3)',
            }),
            'activities': forms.Textarea(attrs={
                'class': TEXTAREA_CLASS,
                'rows': 2,
                'placeholder': 'Hoạt động ngoại khóa, tình nguyện, CLB...',
            }),
            'references': forms.Textarea(attrs={
                'class': TEXTAREA_CLASS,
                'rows': 2,
                'placeholder': 'Thông tin người tham khảo (nếu có)...',
            }),
        }
        labels = {
            'objective': 'Mục tiêu nghề nghiệp',
            'languages': 'Ngoại ngữ',
            'activities': 'Hoạt động & Sở thích',
            'references': 'Người tham khảo',
        }


class CVExperienceForm(forms.ModelForm):
    class Meta:
        model = CVExperience
        fields = ['company', 'position', 'start_date', 'end_date', 'is_current', 'description']
        widgets = {
            'company': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Tên công ty / Tổ chức'}),
            'position': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Chức vụ / Vị trí'}),
            'start_date': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
            'is_current': forms.CheckboxInput(attrs={'class': 'w-4 h-4 rounded text-blue-700'}),
            'description': forms.Textarea(attrs={
                'class': TEXTAREA_CLASS,
                'rows': 3,
                'placeholder': 'Mô tả công việc, thành tích đạt được...',
            }),
        }
        labels = {
            'company': 'Tên công ty / Tổ chức',
            'position': 'Chức vụ / Vị trí',
            'start_date': 'Ngày bắt đầu',
            'end_date': 'Ngày kết thúc',
            'is_current': 'Đang làm việc tại đây',
            'description': 'Mô tả công việc',
        }

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        is_current = cleaned_data.get('is_current')

        if start_date and end_date and end_date < start_date:
            raise forms.ValidationError('Ngày kết thúc phải sau ngày bắt đầu.')
        if not is_current and not end_date:
            raise forms.ValidationError('Vui lòng nhập ngày kết thúc hoặc chọn đang làm việc.')

        return cleaned_data


class CVEducationForm(forms.ModelForm):
    class Meta:
        model = CVEducation
        fields = ['school', 'degree', 'field', 'start_year', 'end_year', 'is_current', 'description']
        widgets = {
            'school': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Trường Đại học / Cao đẳng / ...'}),
            'degree': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Cử nhân / Kỹ sư / Cao học...'}),
            'field': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ngành học'}),
            'start_year': forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': '2020'}),
            'end_year': forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': '2024'}),
            'is_current': forms.CheckboxInput(attrs={'class': 'w-4 h-4 rounded text-blue-700'}),
            'description': forms.Textarea(attrs={'class': TEXTAREA_CLASS, 'rows': 2, 'placeholder': 'Thành tích, học bổng, hoạt động...'}),
        }
        labels = {
            'school': 'Trường / Cơ sở đào tạo',
            'degree': 'Bằng cấp',
            'field': 'Ngành học',
            'start_year': 'Năm bắt đầu',
            'end_year': 'Năm kết thúc',
            'is_current': 'Đang học',
            'description': 'Mô tả thêm',
        }

    def clean(self):
        cleaned_data = super().clean()
        start_year = cleaned_data.get('start_year')
        end_year = cleaned_data.get('end_year')
        is_current = cleaned_data.get('is_current')
        current_year = date.today().year

        if start_year and (start_year < 1950 or start_year > current_year + 1):
            raise forms.ValidationError('Năm bắt đầu không hợp lệ.')
        if end_year and (end_year < 1950 or end_year > current_year + 10):
            raise forms.ValidationError('Năm kết thúc không hợp lệ.')
        if start_year and end_year and end_year < start_year:
            raise forms.ValidationError('Năm kết thúc phải sau năm bắt đầu.')
        if not is_current and not end_year:
            raise forms.ValidationError('Vui lòng nhập năm kết thúc hoặc chọn đang học.')

        return cleaned_data


class CVCertificationForm(forms.ModelForm):
    class Meta:
        model = CVCertification
        fields = ['name', 'issuer', 'issue_date', 'expiry_date', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Tên chứng chỉ / Giải thưởng'}),
            'issuer': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Tổ chức cấp'}),
            'issue_date': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
            'description': forms.Textarea(attrs={'class': TEXTAREA_CLASS, 'rows': 2, 'placeholder': 'Mô tả thêm...'}),
        }
        labels = {
            'name': 'Tên chứng chỉ / Giải thưởng',
            'issuer': 'Tổ chức cấp',
            'issue_date': 'Ngày cấp',
            'expiry_date': 'Ngày hết hạn',
            'description': 'Mô tả',
        }

    def clean(self):
        cleaned_data = super().clean()
        issue_date = cleaned_data.get('issue_date')
        expiry_date = cleaned_data.get('expiry_date')

        if issue_date and expiry_date and expiry_date < issue_date:
            raise forms.ValidationError('Ngày hết hạn phải sau ngày cấp.')

        return cleaned_data
